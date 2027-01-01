from __future__ import annotations

import json
import time
import base64
import socket
import logging
from uuid import uuid4
from typing import TYPE_CHECKING, cast
from functools import partial
from collections.abc import Iterator, AsyncGenerator

import anyio
from pydantic import SecretStr

from .._retry import TRANSIENT_ERRORS, jitter, backoff, rejecting_non_json, is_fatal_status_error
from ..._types import Headers, omit
from ..._utils import is_mapping
from .._tracing import WorkSpan, as_current_span
from ..._exceptions import ConflictError, AuthenticationError
from .._scoped_client import ClientT, _copy_client_with_bearer_auth
from ...types.beta.environments import BetaSelfHostedWork
from ...resources.beta.environments.work import Work, AsyncWork

if TYPE_CHECKING:
    from ..._client import Anthropic, AsyncAnthropic

__all__ = [
    "iter_work",
    "aiter_work",
    "POLL_BLOCK_MS",
]

# API caps block_ms at 999; rely on client-side jitter between empty polls.
POLL_BLOCK_MS = 999
_POLL_BACKOFF_CAP = 60.0
_IDLE_REPORT_INTERVAL = 300.0
STOP_RETRIES = 5
STOP_ATTEMPT_TIMEOUT = 10.0
STOP_TIMEOUT = 60.0
# The client's own timeout can be longer than the lease.
WORK_REQUEST_TIMEOUT = 30.0

log = logging.getLogger(__name__)


class PollDelays:
    def __init__(self, environment_id: str) -> None:
        self._environment_id = environment_id
        self._failures = 0
        self._idle_since: float | None = None
        self._last_report = 0.0

    def after_failed_poll(self, error: Exception) -> float:
        if is_fatal_status_error(error):
            log.error("poll failed permanently error=%s", error)
            raise error

        delay = self.after_failure()
        log.warning("poll failed, backing off attempt=%d backoff=%.1fs error=%s", self._failures, delay, error)
        return delay

    def after_failure(self) -> float:
        self._failures += 1
        return backoff(self._failures, cap=_POLL_BACKOFF_CAP) + jitter(0.0, 1.0)

    def after_empty_poll(self) -> float:
        self._failures = 0
        now = time.monotonic()
        if self._idle_since is None:
            self._idle_since = self._last_report = now
            log.info("idle; polling environment_id=%s for work", self._environment_id)
        elif now - self._last_report >= _IDLE_REPORT_INTERVAL:
            self._last_report = now
            log.info("still polling environment_id=%s; idle for %.0fs", self._environment_id, now - self._idle_since)
        else:
            log.debug("poll returned no work environment_id=%s", self._environment_id)
        return jitter(1.0, 3.0)

    def reset(self) -> None:
        self._failures = 0
        self._idle_since = None


def _default_worker_id() -> str:
    # The API documents anthropic_worker_id as a *unique* id, and multiple
    # workers can share a host, so the hostname alone is not enough — suffix it
    # with a uuid4 so each process gets a distinct, still-readable id.
    return f"{socket.gethostname()}-{uuid4().hex[:12]}"


def iter_work(
    work: Work,
    *,
    environment_id: str,
    worker_id: str | None = None,
    block_ms: int | None = POLL_BLOCK_MS,
    reclaim_older_than_ms: int | None = None,
    drain: bool = False,
    auto_stop: bool = True,
    extra_headers: Headers | None = None,
    _work_span: WorkSpan | None = None,
) -> Iterator[BetaSelfHostedWork]:
    """Iterate work items claimed from a self-hosted environment.

    Each yielded `BetaSelfHostedWork` has already been ack'd, and an item whose
    ack fails is neither yielded nor stopped. The `work`
    resource must be bound to a client authenticated for the environment. Use
    `client.beta.environments.work.poller(...)` for the user-facing entry
    point that constructs a scoped sub-client for you.

    A yielded item may carry a per-item `secret` payload (populated only by
    the poll response); the poller passes it through untouched — consumers
    such as `anthropic.lib.environments.EnvironmentWorker` extract the
    sessions token it carries and prefer that over the environment key for the
    item's downstream calls, as `auto_stop` does. Treat it as opaque and never log it.

    Each item has an OpenTelemetry span, `anthropic.environment.work`, when the
    client has spans. It is open from when the poll returns the item until the
    consumer asks for the next item or stops iterating. It is not the current
    span in the consumer's code, so a span that the consumer starts for the
    item is its sibling.

    Two consumption shapes are supported:

    - **Long-running runner** (`drain=False, auto_stop=True`, the default):
      loops forever, sleeps with jitter on empty polls, and force-stops the item
      when the consuming for-loop body returns or raises. The poller owns the
      whole work-item lifecycle.
    - **Drain-and-dispatch** (`drain=True, auto_stop=False`): returns as soon
      as the queue is empty and never calls `work.stop` — use this when each
      yielded item is handed off to another process (e.g. a webhook handler
      that spawns a sandbox per work item) and that process owns `stop`.

    Args:
      block_ms: How long the server holds an empty poll open (long-poll).
        Pass `None` to omit the param for a non-blocking poll — the server
        rejects `0`. Drain callers usually want `None` so the final empty
        poll returns immediately.
      drain: When True, return after the first empty poll instead of sleeping
        and re-polling. Lets a webhook-driven dispatcher drain the queue and
        respond.
      auto_stop: When True (default), call `work.stop(force=True)` after the consumer's
        loop body completes. Set False when the work item is handed off to
        another process that owns the stop call — otherwise the lease is
        terminated out from under it.
      reclaim_older_than_ms: Forwarded to `work.poll`. Reclaim un-ack'd work
        older than this many ms. Useful in drain mode so a dead runner's
        work re-surfaces on the next webhook delivery.
      extra_headers: Optional headers passed through per request on every
        poll / ack / stop call. They are threaded into each call's `extra_headers=` and are
        never assigned onto the client, so client state is not mutated.
        Credentials and `x-stainless-helper` come from the bound client,
        not this argument; a header given here overrides the bound client's
        same-named default for that one request, so use it for caller
        passthrough (e.g. trace ids), not to set auth.
    """
    work = rejecting_non_json(work)
    worker_id = worker_id or _default_worker_id()
    log.info("poller starting environment_id=%s drain=%s auto_stop=%s", environment_id, drain, auto_stop)
    delays = PollDelays(environment_id)
    # The consumer that gave `_work_span` reads the item's span from it, and ends it before this generator does.
    work_span = _work_span if _work_span is not None else WorkSpan()
    while True:
        try:
            item = work.poll(
                environment_id,
                block_ms=block_ms if block_ms is not None else omit,
                reclaim_older_than_ms=reclaim_older_than_ms if reclaim_older_than_ms is not None else omit,
                anthropic_worker_id=worker_id,
                extra_headers=extra_headers,
            )
        except TRANSIENT_ERRORS as e:
            time.sleep(delays.after_failed_poll(e))
            continue
        if item is None:
            if drain:
                log.info("queue drained environment_id=%s", environment_id)
                return
            time.sleep(delays.after_empty_poll())
            continue
        work_span.start(work._client, item)
        try:
            with as_current_span(work_span.span):
                work.ack(
                    item.id,
                    environment_id=item.environment_id,
                    extra_headers=extra_headers,
                    timeout=WORK_REQUEST_TIMEOUT,
                )
        except TRANSIENT_ERRORS as e:
            log.warning("ack failed work_id=%s error=%s", item.id, e)
            work_span.end(e)
            time.sleep(delays.after_failure())
            continue
        except BaseException as e:
            work_span.end(e)
            raise
        delays.reset()
        log.info("claimed work work_id=%s work_type=%s", item.id, getattr(item.data, "type", None))
        try:
            yield item
        finally:
            stop_error: Exception | None = None
            if auto_stop:
                item_work = with_item_token(cast("Anthropic", work._client), item).beta.environments.work
                stop_item = partial(
                    stop, work_id=item.id, environment_id=item.environment_id, extra_headers=extra_headers
                )
                with as_current_span(work_span.span):
                    stop_error = stop_item(item_work, force=True)
                    if isinstance(stop_error, AuthenticationError):
                        # Not forced, because another worker may be serving the item by now.
                        stop_error = stop_item(work, force=False)
            work_span.end(stop_error)


def stop(
    work: Work, work_id: str, *, environment_id: str, force: bool, extra_headers: Headers | None
) -> Exception | None:
    """Returns its error instead of raising it, because it runs in `finally` blocks."""
    try:
        rejecting_non_json(work, max_retries=STOP_RETRIES).stop(
            work_id,
            environment_id=environment_id,
            force=force,
            extra_headers=extra_headers,
            timeout=STOP_ATTEMPT_TIMEOUT,
        )
    except ConflictError:
        pass  # the item has already stopped
    except Exception as e:
        log.error("stop failed work_id=%s error=%r", work_id, e)
        return e
    return None


async def aiter_work(
    work: AsyncWork,
    *,
    environment_id: str,
    worker_id: str | None = None,
    block_ms: int | None = POLL_BLOCK_MS,
    reclaim_older_than_ms: int | None = None,
    drain: bool = False,
    auto_stop: bool = True,
    extra_headers: Headers | None = None,
    _work_span: WorkSpan | None = None,
) -> AsyncGenerator[BetaSelfHostedWork, None]:
    """Async version of `iter_work`. See its docstring for semantics,
    including how `extra_headers` is passed through per request.
    """
    work = rejecting_non_json(work)
    worker_id = worker_id or _default_worker_id()
    log.info("poller starting environment_id=%s drain=%s auto_stop=%s", environment_id, drain, auto_stop)
    delays = PollDelays(environment_id)
    # The consumer that gave `_work_span` reads the item's span from it, and ends it before this generator does.
    work_span = _work_span if _work_span is not None else WorkSpan()
    while True:
        try:
            item = await work.poll(
                environment_id,
                block_ms=block_ms if block_ms is not None else omit,
                reclaim_older_than_ms=reclaim_older_than_ms if reclaim_older_than_ms is not None else omit,
                anthropic_worker_id=worker_id,
                extra_headers=extra_headers,
            )
        except TRANSIENT_ERRORS as e:
            await anyio.sleep(delays.after_failed_poll(e))
            continue
        if item is None:
            if drain:
                log.info("queue drained environment_id=%s", environment_id)
                return
            await anyio.sleep(delays.after_empty_poll())
            continue
        work_span.start(work._client, item)
        try:
            with as_current_span(work_span.span):
                await work.ack(
                    item.id,
                    environment_id=item.environment_id,
                    extra_headers=extra_headers,
                    timeout=WORK_REQUEST_TIMEOUT,
                )
        except TRANSIENT_ERRORS as e:
            log.warning("ack failed work_id=%s error=%s", item.id, e)
            work_span.end(e)
            await anyio.sleep(delays.after_failure())
            continue
        except BaseException as e:
            work_span.end(e)
            raise
        delays.reset()
        log.info("claimed work work_id=%s work_type=%s", item.id, getattr(item.data, "type", None))
        try:
            yield item
        finally:
            stop_error: Exception | None = None
            if auto_stop:
                item_work = with_item_token(cast("AsyncAnthropic", work._client), item).beta.environments.work
                stop_item = partial(
                    async_stop, work_id=item.id, environment_id=item.environment_id, extra_headers=extra_headers
                )
                with as_current_span(work_span.span):
                    stop_error = await stop_item(item_work, force=True)
                    if isinstance(stop_error, AuthenticationError):
                        # Not forced, because another worker may be serving the item by now.
                        stop_error = await stop_item(work, force=False)
            work_span.end(stop_error)


async def async_stop(
    work: AsyncWork, work_id: str, *, environment_id: str, force: bool, extra_headers: Headers | None
) -> Exception | None:
    """Async version of `stop`, which a cancellation does not interrupt."""
    try:
        with anyio.fail_after(STOP_TIMEOUT, shield=True):
            await rejecting_non_json(work, max_retries=STOP_RETRIES).stop(
                work_id,
                environment_id=environment_id,
                force=force,
                extra_headers=extra_headers,
                timeout=STOP_ATTEMPT_TIMEOUT,
            )
    except ConflictError:
        pass  # the item has already stopped
    except Exception as e:
        log.error("stop failed work_id=%s error=%r", work_id, e)
        return e
    return None


def with_item_token(client: ClientT, item: BetaSelfHostedWork) -> ClientT:
    token = sessions_token_from_secret(item.secret)
    if token is None:
        return client
    return _copy_client_with_bearer_auth(client, auth_token=token.get_secret_value(), helper="environments-work-poller")


def sessions_token_from_secret(secret: str | None) -> SecretStr | None:
    """`secret` is URL-safe base64 of JSON. Never log it or the token."""
    if not secret:
        return None
    try:
        payload: object = json.loads(base64.urlsafe_b64decode(secret + "=" * (-len(secret) % 4)))
    except (ValueError, TypeError):
        return None
    token = payload.get("sessions_token") if is_mapping(payload) else None
    return SecretStr(token) if isinstance(token, str) and token else None
