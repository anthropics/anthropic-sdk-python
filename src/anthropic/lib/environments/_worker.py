"""The self-hosted environment worker — the full composition of the
work poller and the per-session tool runner.

Build one from the generated work resource:

```py
client.beta.environments.work.worker(environment_id=..., environment_key=...)
```

or construct it directly:

```py
from anthropic.lib.environments import EnvironmentWorker

EnvironmentWorker(client, environment_id=..., environment_key=...)
```

`EnvironmentWorker.handle_item` runs the per-work-item flow for a
single work item you've already claimed (e.g. an `ant beta:worker poll --on-work` script
handed one to a fresh process); with no arguments it reads the `ANTHROPIC_*`
env vars that command sets.
"""

from __future__ import annotations

import os
import sys
import logging
from typing import TYPE_CHECKING, Union, overload
from functools import partial
from contextlib import aclosing
from collections.abc import Callable, Sequence, Awaitable
from typing_extensions import deprecated

import anyio
from pydantic import SecretStr

from ._lease import Lease
from .._retry import rejecting_non_json
from ._poller import WORK_REQUEST_TIMEOUT, aiter_work, sessions_token_from_secret
from ..._types import Headers, NotGiven, not_given
from .._tracing import WorkSpan, as_current_span
from .._scoped_client import _copy_client_with_bearer_auth
from ..tools._memories import (
    MEMORY_FLUSH_TIMEOUT,
    MIN_MEMORY_SYNC_INTERVAL,
    DEFAULT_MEMORY_SYNC_INTERVAL,
    MemoryDeleteMode,
    SessionMemoryError,
    SessionMemoryStores,
    _check_sync_interval,
)
from ..tools._deprecations import UNRESTRICTED_PATHS_DEPRECATION, reject_unrestricted_paths
from ...types.beta.environments import BetaSelfHostedWork
from ..tools._beta_session_runner import (
    DEFAULT_MAX_IDLE,
    DEFAULT_MAX_CONCURRENT_CALLS,
    BetaAnyRunnableTool,
    _run_session_tools,
    check_max_concurrent_calls,
)

if TYPE_CHECKING:
    from ..._client import AsyncAnthropic
    from ...types.beta import BetaManagedAgentsSession
    from ..tools.agent_toolset import AgentToolContext

__all__ = [
    "EnvironmentWorker",
    "EnvironmentWorkerTools",
    "DEFAULT_MEMORY_SYNC_INTERVAL",
    "MIN_MEMORY_SYNC_INTERVAL",
    "MEMORY_FLUSH_TIMEOUT",
]

log = logging.getLogger(__name__)

# A fixed tool list, or a factory invoked once per claimed session with that
# session's `AgentToolContext` — use the factory form to bind
# `beta_agent_toolset_20260401` (or any tool that needs the workdir /
# session id) to the right session.
EnvironmentWorkerTools = Union[
    Sequence[BetaAnyRunnableTool], Callable[["AgentToolContext"], Sequence[BetaAnyRunnableTool]]
]


def _has_memory_store(session: BetaManagedAgentsSession) -> bool:
    """True when the session has at least one memory store attached."""
    return any(r.type == "memory_store" for r in session.resources)


def _require(value: str | None, *, name: str, env_var: str) -> str:
    """Fall back to `env_var` for `value`; raise a clear error if still empty.

    The `ANTHROPIC_*` env vars are the ones the `ant beta:worker poll --on-work`
    command sets on the process it spawns for a claimed work item.
    """
    resolved = value or os.environ.get(env_var)
    if not resolved:
        raise ValueError(f"handle_item: {name} is required — pass it or set {env_var}")
    return resolved


class EnvironmentWorker:
    """Run a self-hosted environment worker.

    Composed from the work poller (`client.beta.environments.work.poller`)
    and the per-session `SessionToolRunner`. For each work item it claims the
    item with a first heartbeat, builds the per-session `AgentToolContext`,
    downloads the session agent's skills, and runs a session tool runner for the
    session while it keeps the lease. Then it force-stops the item, unless the
    lease was lost, and polls again.

    The `environment_key` is the worker's standing credential: polling
    always uses it, and per-session calls fall back to it when a work item's
    `secret` doesn't yield a sessions token (every request rides a
    Bearer-only scoped sub-client, never the parent client's API key).
    `handle_item` can run without it when the work item's `secret`
    carries a sessions token — that token then authorizes every per-item call.

    Async only — `run` loops forever, so bound it (cancel the task or wrap
    it in `asyncio.wait_for`) when you want it to stop.

    Use `handle_item` if you already hold a claimed work item (e.g. an
    `ant beta:worker poll --on-work` script handed one to a fresh process) and just
    want the per-item flow without the poll loop — with no arguments it reads the
    `ANTHROPIC_*` env vars that command sets, so `environment_id` (only used
    by `run`) isn't needed.

    Prefer `client.beta.environments.work.worker(...)` to build one; the direct
    constructor below is equivalent.

    Example:

    ```py
    from anthropic import AsyncAnthropic

    client = AsyncAnthropic()

    # Long-running daemon: poll for work, serve each session, loop.
    await client.beta.environments.work.worker(
        environment_id=environment_id,
        environment_key=environment_key,
        workdir="/workspace",
    ).run()

    # Already-claimed item (e.g. inside `ant beta:worker poll --on-work ...`):
    await client.beta.environments.work.worker(workdir="/workspace").handle_item()

    # Equivalent, constructing the worker directly:
    from anthropic.lib.environments import EnvironmentWorker

    await EnvironmentWorker(client, workdir="/workspace").handle_item()
    ```

    Args:
      client: The async Anthropic client.
      environment_id: The self-hosted environment to poll for work. Required by
        `run`; not used by `handle_item`.
      environment_key: The environment key authorizes polling, and the calls for
        an item whose secret has no sessions token. Required by `run`; `handle_item` falls back to
        it (then to `ANTHROPIC_ENVIRONMENT_KEY`) when not passed one, and
        requires it only when the work item carries no `work_secret`.
      tools: Tools to expose to each claimed session. Either a fixed list, or a
        factory invoked once per session with that session's
        `AgentToolContext`. Defaults to
        `beta_agent_toolset_20260401(env)` (the standard
        `agent_toolset_20260401` set bound to the per-session context).
        Async tools share the event loop with the lease heartbeat, so keep
        them non-blocking.
      workdir: Base directory for the per-session `AgentToolContext`.
        Defaults to `os.getcwd` captured when the worker is constructed, so a
        `chdir` between constructing the worker and serving a session does not
        change where tools resolve paths.
      unrestricted_paths: Deprecated and no longer accepted; passing either value
        raises `TypeError` (see `AgentToolContext`).
      max_idle: Forwarded to the session tool runner — seconds to keep running
        after the session goes idle with any `stop_reason` but `requires_action`.
        Defaults to `anthropic.lib.environments.DEFAULT_MAX_IDLE` (60s). `None`
        disables it.
      max_concurrent_calls: Forwarded to the session tool runner — how many calls of
        a session may run at once. Calls run one at a time by default. The calls of
        one session thread run one at a time, unless the session has async tools.
        Then only its calls of the same agent toolset tool do, and `write` and `edit`
        count as one tool. `None` sets no limit. A value below 1 raises `ValueError`.
      tool_timeout: Forwarded to the session tool runner — seconds before a running
        tool call is cancelled and an error result is posted. Defaults to `TOOL_TIMEOUT`
        (325 s). Raise this for tools that perform long-running operations such as
        large builds or batch file processing.
      memory_sync_interval: How often (seconds) to sync the session's
        attached memory stores back while it runs — checked after each
        dispatched tool call, plus one final sync when the session ends
        cleanly. Defaults to `DEFAULT_MEMORY_SYNC_INTERVAL` (15s).
        The interval floors at `MIN_MEMORY_SYNC_INTERVAL` (5s): any
        value below it raises `ValueError` — each sync lists every
        attached store, and a tighter cadence would hammer the memory
        endpoints.
        The worker also uploads when the session goes idle.
        A `write` or `edit` of a memory file fails unless the store saves it.
        A `bash` call uploads the memory files that changed, and its result names
        those that are not saved.
        A session that ends on an error or cancel instead gets a
        push-only flush — best-effort, bounded by
        `MEMORY_FLUSH_TIMEOUT` like the final sync, with a warning
        logged when either bound cuts work off; it deletes and pulls
        nothing, so an errored session can still lose its last edits.
        `None` disables memory download and sync entirely. Memory
        stores are only touched for work items whose `secret` carries a
        `sessions_token`; while memory sync is enabled, a work item
        without one fails when its session has memory stores attached,
        because those stores cannot be mounted without the token. With
        `None` the same item runs, without memory, and nothing is
        logged — disabling sync is the operator's explicit choice.
      memory_sync_deletions: Whether a file deleted locally in a memory
        store's folder may delete its server memory. `"log_only"` runs
        the same checks and only logs — use it to watch a deployment
        before trusting `"enabled"`; `"disabled"` never deletes.
        Uploads and pulls are unaffected. Defaults to `"enabled"`.
      worker_id: Optional identifier sent on each poll. Defaults to a unique,
        hostname-prefixed id.
      extra_headers: Optional headers sent on every call the worker makes
        (poll / ack / stop / heartbeat, the read of the session, skill and
        memory requests, and the session tool runner's requests). They are
        never assigned onto `client`, so its state is not mutated. Auth and `x-stainless-helper` are
        supplied by the worker's scoped sub-clients (and the parent client's
        `default_headers` propagate via their `client.copy()`); a header
        given here overrides a scoped client's same-named default for that
        request, so use it for caller passthrough (e.g. trace ids), not auth.
    """

    @overload
    def __init__(
        self,
        client: AsyncAnthropic,
        *,
        environment_id: str | None = None,
        environment_key: str | None = None,
        tools: EnvironmentWorkerTools | None = None,
        workdir: str | os.PathLike[str] | None = None,
        max_file_bytes: int | None | NotGiven = not_given,
        max_idle: float | None = DEFAULT_MAX_IDLE,
        max_concurrent_calls: int | None = DEFAULT_MAX_CONCURRENT_CALLS,
        tool_timeout: float | None = None,
        memory_sync_interval: float | None = DEFAULT_MEMORY_SYNC_INTERVAL,
        memory_sync_deletions: MemoryDeleteMode = "enabled",
        worker_id: str | None = None,
        extra_headers: Headers | None = None,
    ) -> None: ...

    @overload
    @deprecated(UNRESTRICTED_PATHS_DEPRECATION)
    def __init__(
        self,
        client: AsyncAnthropic,
        *,
        environment_id: str | None = None,
        environment_key: str | None = None,
        tools: EnvironmentWorkerTools | None = None,
        workdir: str | os.PathLike[str] | None = None,
        unrestricted_paths: bool,
        max_file_bytes: int | None | NotGiven = not_given,
        max_idle: float | None = DEFAULT_MAX_IDLE,
        max_concurrent_calls: int | None = DEFAULT_MAX_CONCURRENT_CALLS,
        tool_timeout: float | None = None,
        memory_sync_interval: float | None = DEFAULT_MEMORY_SYNC_INTERVAL,
        memory_sync_deletions: MemoryDeleteMode = "enabled",
        worker_id: str | None = None,
        extra_headers: Headers | None = None,
    ) -> None: ...

    def __init__(
        self,
        client: AsyncAnthropic,
        *,
        environment_id: str | None = None,
        environment_key: str | None = None,
        tools: EnvironmentWorkerTools | None = None,
        workdir: str | os.PathLike[str] | None = None,
        unrestricted_paths: bool | NotGiven = not_given,
        max_file_bytes: int | None | NotGiven = not_given,
        max_idle: float | None = DEFAULT_MAX_IDLE,
        max_concurrent_calls: int | None = DEFAULT_MAX_CONCURRENT_CALLS,
        tool_timeout: float | None = None,
        memory_sync_interval: float | None = DEFAULT_MEMORY_SYNC_INTERVAL,
        memory_sync_deletions: MemoryDeleteMode = "enabled",
        worker_id: str | None = None,
        extra_headers: Headers | None = None,
    ) -> None:
        reject_unrestricted_paths(unrestricted_paths)
        self._client = client
        self._environment_id = environment_id
        self._environment_key = environment_key
        self._tools = tools
        self._workdir: str | os.PathLike[str] = os.getcwd() if workdir is None else workdir
        self._max_file_bytes = max_file_bytes
        self._max_idle = max_idle
        check_max_concurrent_calls(max_concurrent_calls)
        self._max_concurrent_calls = max_concurrent_calls
        self._tool_timeout = tool_timeout
        if memory_sync_interval is not None:
            _check_sync_interval(memory_sync_interval)
        self._memory_sync_interval = memory_sync_interval
        self._memory_sync_deletions: MemoryDeleteMode = memory_sync_deletions
        self._worker_id = worker_id
        self._extra_headers = extra_headers

    def _tools_for(self, env: AgentToolContext) -> Sequence[BetaAnyRunnableTool]:
        if callable(self._tools):
            return self._tools(env)
        if self._tools is not None:
            return self._tools
        # Lazy import: keeps the host-only `agent_toolset` module out of this
        # module's import graph.
        from ..tools.agent_toolset import beta_agent_toolset_20260401

        return beta_agent_toolset_20260401(env)

    async def run(self) -> None:
        """Poll the environment and service each claimed session until cancelled.

        Loops forever; cancel the task (or wrap it in `asyncio.wait_for`)
        to stop it. Equivalent to claiming work items via
        `client.beta.environments.work.poller` and running the per-item flow
        for each.

        Each work item has the poller's OpenTelemetry span,
        `anthropic.environment.work`, when the client has spans. It is the
        current span while the item is handled, so the spans of the worker's
        requests and tools for the item are its children. `handle_item` has no
        such span.

        Raises:
          ValueError: if `environment_id` / `environment_key` were not passed
            to the constructor.
        """
        environment_id = self._environment_id
        if environment_id is None or self._environment_key is None:
            raise ValueError("EnvironmentWorker.run: environment_id and environment_key are required to poll for work")
        poll_client = _copy_client_with_bearer_auth(
            self._client, auth_token=self._environment_key, helper="environments-work-poller"
        )
        work_span = WorkSpan()
        work_items = aiter_work(
            poll_client.beta.environments.work,
            environment_id=environment_id,
            worker_id=self._worker_id,
            auto_stop=False,
            extra_headers=self._extra_headers,
            _work_span=work_span,
        )
        async with aclosing(work_items):
            async for work_item in work_items:
                try:
                    await self._handle_polled(work_item, work_span)
                except Exception as e:
                    work_span.end(e)
                    log.error("work item failed work_id=%s", work_item.id, exc_info=e)
                except BaseException as e:
                    work_span.end(e)
                    raise

    async def _handle_polled(self, work_item: BetaSelfHostedWork, work_span: WorkSpan) -> None:
        # The queue can have items of types that the generated type does not model.
        work_type: str = work_item.data.type
        item_run = WorkItemRun(
            worker=self,
            work_id=work_item.id,
            environment_id=work_item.environment_id,
            session_id=work_item.data.id if work_type == "session" else None,
            secret=SecretStr(work_item.secret or ""),
            environment_key=SecretStr(self._environment_key or ""),
        )
        try:
            with as_current_span(work_span.span):
                await item_run.handle()
        finally:
            # An error after the lease was lost is a result of losing it, not a failed item.
            if item_run.lease.lost:
                work_span.end(finished=False)

    async def handle_item(
        self,
        *,
        work_id: str | None = None,
        environment_id: str | None = None,
        session_id: str | None = None,
        environment_key: str | None = None,
        work_secret: str | None = None,
    ) -> None:
        """Service a single, already-claimed work item without the poll loop.

        Claims the item with a first heartbeat, builds the per-session
        `AgentToolContext` (workdir from this worker's options), downloads the
        session agent's skills, and runs a `SessionToolRunner` for the session
        while it keeps the lease. It force-stops the work item on exit (whether
        the runner finishes normally, raises, or the API signals shutdown),
        unless the lease was lost: the item may then be queued again or held by
        another worker, and a failure is logged and not raised.

        Use this when something else does the claiming — e.g. an
        `ant beta:worker poll --on-work` script that hands an already-claimed item to a
        fresh process. `work_id` / `environment_id` / `session_id` fall
        back to `ANTHROPIC_WORK_ID` / `ANTHROPIC_ENVIRONMENT_ID` /
        `ANTHROPIC_SESSION_ID` (the env vars that command sets) when not
        passed; `environment_key` resolves in order: the explicit argument,
        then this worker's own `environment_key`, then
        `ANTHROPIC_ENVIRONMENT_KEY` — so with no arguments inside that command
        it just works. It is required only when no `work_secret` is present:
        a sandbox that hands the process only the work secret (e.g. a pod that
        must never hold the environment key) runs on the secret's sessions
        token alone.

        `work_secret` is the work item's per-item `secret` payload from the
        poll response, falling back to `ANTHROPIC_WORK_SECRET`. Unlike the
        others it is optional. When present, the sessions token extracted from
        it is preferred as the Bearer credential for this item's heartbeat,
        force-stop, and session calls. When it yields no token, those calls use
        `environment_key` — and with no `environment_key` either, the item
        fails rather than run unauthenticated.

        The work item of a session that has already terminated is force-stopped
        without running any tools, so the lease doesn't sit until TTL.

        Raises:
          ValueError: if any of `work_id` / `environment_id` / `session_id`
            is still empty after the fallbacks; if `environment_key` is, while
            no `work_secret` is present; or if the `work_secret` yields no
            sessions token and there is no `environment_key` to fall back to.
          SessionMemoryError: if the session has memory stores attached but
            they cannot be mounted — the work item carried no
            `sessions_token`, or a store failed to download.
          APIStatusError: if the API refuses the first heartbeat or a read of
            the session permanently.
        """
        work_id = _require(work_id, name="work_id", env_var="ANTHROPIC_WORK_ID")
        environment_id = _require(environment_id, name="environment_id", env_var="ANTHROPIC_ENVIRONMENT_ID")
        session_id = _require(session_id, name="session_id", env_var="ANTHROPIC_SESSION_ID")
        secret = SecretStr(work_secret or os.environ.get("ANTHROPIC_WORK_SECRET", ""))
        key = SecretStr(environment_key or self._environment_key or os.environ.get("ANTHROPIC_ENVIRONMENT_KEY", ""))
        if not key and not secret:
            raise ValueError(
                "handle_item: environment_key is required when there is no work secret — pass it, "
                "construct the worker with it, or set ANTHROPIC_ENVIRONMENT_KEY"
            )

        await WorkItemRun(
            worker=self,
            work_id=work_id,
            environment_id=environment_id,
            session_id=session_id,
            secret=secret,
            environment_key=key,
        ).handle()


class WorkItemRun:
    def __init__(
        self,
        *,
        worker: EnvironmentWorker,
        work_id: str,
        environment_id: str,
        session_id: str | None,
        secret: SecretStr,
        environment_key: SecretStr,
    ) -> None:
        sessions_token = sessions_token_from_secret(secret.get_secret_value())
        item_credential = sessions_token or environment_key
        if not item_credential:
            raise ValueError(
                "the work secret carries no sessions token and no environment key is set — provide a work "
                "secret whose payload carries a sessions token, or provide the environment key"
            )
        if secret.get_secret_value() and sessions_token is None:
            log.warning(
                "work item carried a secret payload but no sessions token could be extracted; "
                "falling back to the environment key work_id=%s",
                work_id,
            )

        self._worker = worker
        self._work_id = work_id
        self._session_id = session_id
        self._has_sessions_token = sessions_token is not None
        self._client = _copy_client_with_bearer_auth(
            worker._client,
            auth_token=item_credential.get_secret_value(),
            helper="environments-worker",
            headers=worker._extra_headers,
        )
        self._memory = SessionMemoryStores(
            self._client,
            workdir=worker._workdir,
            sync_interval=worker._memory_sync_interval or DEFAULT_MEMORY_SYNC_INTERVAL,
            sync_deletions=worker._memory_sync_deletions,
        )
        self.lease = Lease(
            work=self._client.beta.environments.work,
            work_id=work_id,
            environment_id=environment_id,
            extra_headers=worker._extra_headers,
        )

        self._memory_lock = anyio.Lock()
        """Held for one sync, flush, or write to a memory file."""

        self._waiting_for_memory_lock: set[Callable[[], Awaitable[None]]] = set()

    async def handle(self) -> None:
        await self.lease.hold_during(self._serve_session)

    async def _serve_session(self) -> None:
        if self._session_id is None:
            log.info("skipping a work item that is not for a session work_id=%s", self._work_id)
            return

        # A failed read would stop the item, so retry while the lease lasts.
        sessions = rejecting_non_json(self._client.beta.sessions, max_retries=sys.maxsize)
        session = await sessions.retrieve(
            self._session_id, extra_headers=self._worker._extra_headers, timeout=WORK_REQUEST_TIMEOUT
        )
        if session.status == "terminated":
            log.info(
                "skipping the work item of a terminated session work_id=%s session_id=%s", self._work_id, session.id
            )
            return

        try:
            await self._download_memory(session)
            await self._run_tools(session)
            # Only after a clean end, because the final sync sends deletions without waiting to confirm them.
            await self._save_within_timeout(
                self._memory.finish, "final memory sync", "the flush that follows still uploads changed files"
            )
        finally:
            with anyio.CancelScope(shield=True):
                # Also after the final sync, which may have failed.
                await self._save_within_timeout(
                    self._memory.flush_writes, "memory flush", "changed files it had not uploaded yet are not saved"
                )
                await self._memory.dispose()

    async def _download_memory(self, session: BetaManagedAgentsSession) -> None:
        if self._worker._memory_sync_interval is None:
            return
        if not self._has_sessions_token and _has_memory_store(session):
            raise SessionMemoryError(
                "cannot mount the session's memories: the work item carried no sessions token "
                f"(work_id={self._work_id}, session_id={self._session_id}); "
                "the memory endpoints reject the environment key, so the poller must issue a per-item "
                "`secret` carrying `sessions_token`, or set `memory_sync_interval=None` to run without memory"
            )
        await self._memory.download(session)

    async def _run_tools(self, session: BetaManagedAgentsSession) -> None:
        # Imported here so that a process that only polls does not load the host-only tools.
        from ..tools.agent_toolset import AgentToolContext

        worker = self._worker
        workdir = os.path.abspath(worker._workdir)
        env = AgentToolContext(
            workdir=worker._workdir,
            allowed_roots=[root for root in self._memory.roots if not root.is_relative_to(workdir)],
            read_only_roots=self._memory.read_only_roots,
            max_file_bytes=worker._max_file_bytes,
            client=self._client,
            session=session,
        )
        env._write_memory_file = partial(self._memory.write_file, lock=self._memory_lock)
        env._save_memory_files = partial(self._memory.save_changed_files, lock=self._memory_lock)
        try:
            await env.__aenter__()
            async with _run_session_tools(
                self._client,
                session.id,
                tools=worker._tools_for(env),
                max_idle=worker._max_idle,
                max_concurrent_calls=worker._max_concurrent_calls,
                tool_timeout=worker._tool_timeout,
                environment_key=self._client.auth_token,
                extra_headers=worker._extra_headers,
                send_retry_window=lambda: self.lease.ttl,
                is_replaced=lambda: self.lease.lost,
                on_idle=partial(self._save_in_turn, self._flush_after_idle),
                on_yield=partial(self._save_in_turn, self._memory.sync_if_due),
                on_call_stopped=self._memory.restore_missing,
            ) as calls:
                async for _ in calls:
                    pass
        finally:
            with anyio.CancelScope(shield=True):
                await env.__aexit__()

    async def _save_in_turn(self, save: Callable[[], Awaitable[None]]) -> None:
        if save in self._waiting_for_memory_lock:
            return
        self._waiting_for_memory_lock.add(save)
        async with self._memory_lock:
            self._waiting_for_memory_lock.remove(save)
            await save()

    async def _flush_after_idle(self) -> None:
        with anyio.move_on_after(MEMORY_FLUSH_TIMEOUT):
            await self._memory.flush_writes()

    async def _save_within_timeout(self, save: Callable[[], Awaitable[None]], name: str, if_cut_off: str) -> None:
        with anyio.move_on_after(MEMORY_FLUSH_TIMEOUT, shield=True) as scope:
            await save()
        if scope.cancelled_caught:
            log.warning(
                "%s cut off after %gs; %s work_id=%s session_id=%s",
                name,
                MEMORY_FLUSH_TIMEOUT,
                if_cut_off,
                self._work_id,
                self._session_id,
            )
