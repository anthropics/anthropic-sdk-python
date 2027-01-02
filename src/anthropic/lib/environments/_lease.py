from __future__ import annotations

import math
import logging
import itertools
from typing import Literal
from collections.abc import Callable, Awaitable

import anyio

from .._retry import TRANSIENT_ERRORS, jitter, backoff, rejecting_non_json, is_fatal_status_error
from ._poller import WORK_REQUEST_TIMEOUT, async_stop
from ..._types import Headers
from ..._exceptions import AuthenticationError
from ...types.beta.environments import BetaSelfHostedWorkHeartbeatResponse, BetaHeartbeatPreconditionFailedError
from ...resources.beta.environments.work import AsyncWork

HEARTBEAT_INTERVAL = 30.0
# How long a heartbeat in flight may delay the stop.
HEARTBEAT_GRACE = 5.0
# The API's default lease TTL.
CLAIM_TIMEOUT = 300.0

log = logging.getLogger(__name__)


class Lease:
    def __init__(self, *, work: AsyncWork, work_id: str, environment_id: str, extra_headers: Headers | None) -> None:
        self.ttl = CLAIM_TIMEOUT

        self._end: Literal["shutdown", "lost"] | None = None

        self._lost_at = math.inf
        """When the lease expires, while `serve` outlasts the heartbeats that were cancelled."""

        self._error: Exception | None = None
        """Raised by `hold_during` outside the task group, which would wrap it in an exception group."""

        self._work = rejecting_non_json(work, max_retries=0)
        self._work_id = work_id
        self._environment_id = environment_id
        self._extra_headers = extra_headers
        self._claimed = anyio.Event()
        self._last_heartbeat = "NO_HEARTBEAT"
        self._heartbeat_scope = anyio.CancelScope()
        self._heartbeat_due_at = anyio.current_time()
        self._expires_at = self._heartbeat_due_at + self.ttl

    @property
    def lost(self) -> bool:
        """Whether another worker may hold the item."""
        return self._end == "lost" or anyio.current_time() >= self._lost_at

    async def hold_during(self, serve: Callable[[], Awaitable[None]]) -> None:
        """Runs `serve` once the item is claimed, cancels it when the lease ends, and then stops the item."""
        try:
            async with anyio.create_task_group() as tg:
                tg.start_soon(self._heartbeat_until_end, tg.cancel_scope)
                try:
                    await self._claimed.wait()
                    await serve()
                except Exception as e:
                    self._error = e
                finally:
                    if self.lost:
                        self._end = "lost"
                    scope = self._heartbeat_scope
                    scope.deadline = min(scope.deadline, anyio.current_time() + HEARTBEAT_GRACE)
                tg.cancel_scope.cancel()
        finally:
            self._lost_at = math.inf
            await self._stop_if_held()
        if self._error is not None and self.lost and self._claimed.is_set():
            log.error("work item failed after its lease was lost work_id=%s", self._work_id, exc_info=self._error)
        elif self._error is not None:
            raise self._error

    async def _heartbeat_until_end(self, serving: anyio.CancelScope) -> None:
        try:
            while self._end is None:
                await anyio.sleep_until(self._heartbeat_due_at)
                await self._extend()
        finally:
            if self._end is None:
                self._lost_at = self._expires_at
        serving.cancel()

    async def _stop_if_held(self) -> None:
        if self.lost:
            log.info("lease lost; not stopping the work item work_id=%s", self._work_id)
            return
        error = await async_stop(
            self._work,
            self._work_id,
            environment_id=self._environment_id,
            force=True,
            extra_headers=self._extra_headers,
        )
        if isinstance(error, AuthenticationError):
            self._end = "lost"

    async def _extend(self) -> None:
        with anyio.CancelScope(deadline=self._expires_at):
            for attempt in itertools.count():
                try:
                    return await self._send_heartbeat()
                except BetaHeartbeatPreconditionFailedError as e:
                    # API ISSUE: our heartbeat whose response was lost causes the same 412 as another worker's.
                    log.error("lease lost: heartbeat precondition failed work_id=%s error=%s", self._work_id, e)
                    self._end = "lost"
                    return
                except (*TRANSIENT_ERRORS, TimeoutError) as e:
                    if is_fatal_status_error(e):
                        log.error("permanent heartbeat failure work_id=%s error=%s", self._work_id, e)
                        self._end = "lost"
                        if not self._claimed.is_set():
                            self._error = e
                        return
                    log.warning("transient heartbeat failure work_id=%s error=%r", self._work_id, e)

                delay = backoff(attempt, cap=HEARTBEAT_INTERVAL)
                await anyio.sleep(jitter(delay / 2, delay))
        log.error("lease assumed lost: no heartbeat succeeded in time work_id=%s", self._work_id)
        self._end = "lost"

    async def _send_heartbeat(self) -> None:
        sent_at = anyio.current_time()
        # The response decides whether to stop the item. A late one still extends a lease that nothing has ended.
        with anyio.fail_after(WORK_REQUEST_TIMEOUT, shield=True) as self._heartbeat_scope:
            heartbeat = await self._work.heartbeat(
                self._work_id,
                environment_id=self._environment_id,
                expected_last_heartbeat=self._last_heartbeat,
                extra_headers=self._extra_headers,
            )
            self._record_response(heartbeat, sent_at)

    def _record_response(self, heartbeat: BetaSelfHostedWorkHeartbeatResponse, sent_at: float) -> None:
        if not heartbeat.lease_extended:
            log.info("heartbeat signals shutdown work_id=%s state=%s", self._work_id, heartbeat.state)
            self._end = "shutdown"
            return

        self._heartbeat_due_at = sent_at + min(heartbeat.ttl_seconds / 2, HEARTBEAT_INTERVAL)
        self.ttl = heartbeat.ttl_seconds
        self._expires_at = sent_at + self.ttl
        self._last_heartbeat = heartbeat.last_heartbeat
        self._claimed.set()
