"""The sessions-side tool runner, the managed-agents counterpart to
`client.beta.messages.tool_runner`.

`SessionToolRunner` attaches to a managed-agents session, runs the tool calls
that the session is waiting on against a local tool registry, posts each result
back, and yields one `DispatchedToolCall` per call. It does **not** touch the
work-item lease. Wrap it in `anthropic.lib.environments.EnvironmentWorker` if
you need heartbeating / force-stop.
"""

from __future__ import annotations

import json
import math
import asyncio
import logging
import functools
import itertools
import contextlib
from typing import TYPE_CHECKING, Any, Union, Literal, cast
from dataclasses import dataclass
from collections.abc import Set, Mapping, Callable, Iterator, Sequence, Awaitable, Container, Coroutine, AsyncIterator

import anyio
import sniffio
from anyio.abc import TaskGroup
from anyio.lowlevel import checkpoint
from anyio.streams.memory import MemoryObjectSendStream

from .._retry import TRANSIENT_ERRORS, jitter, backoff, rejecting_non_json, is_fatal_status_error
from ..._types import Headers, OpenTelemetryOptions
from ..._models import BaseModel
from .._tracing import tool_use_span
from ..._streaming import AsyncStream
from ..._exceptions import APIStatusError
from ._tool_dispatch import (
    _SYNC_RUNNABLES,
    SessionThread,
    tool_registry,
    run_runnable_tool,
    tool_error_content,
    tool_result_content,
    current_session_thread,
)
from .._scoped_client import copy_scoped_client, _copy_client_with_bearer_auth
from ._beta_functions import (
    ToolError,
    BetaRunnableTool,
    BetaAsyncRunnableTool,
    BetaFunctionToolResultType,
    aclose_runnable_tool,
)
from .._stainless_helpers import helper_header
from ...types.beta.sessions import (
    BetaManagedAgentsSessionEvent,
    BetaManagedAgentsSessionEventType,
    BetaManagedAgentsAgentToolUseEvent,
    BetaManagedAgentsStreamSessionEvents,
    BetaManagedAgentsSessionStatusIdleEvent,
    BetaManagedAgentsAgentCustomToolUseEvent,
    BetaManagedAgentsUserToolResultEventParams,
    BetaManagedAgentsSessionThreadStatusIdleEvent,
    BetaManagedAgentsUserCustomToolResultEventParams,
    BetaManagedAgentsSessionThreadStatusTerminatedEvent,
)
from ...types.beta.beta_tool_result_block_param import Content as BetaContent
from ...types.beta.sessions.beta_managed_agents_user_tool_result_event_params import Content as _SessionContent

if TYPE_CHECKING:
    from ..._client import AsyncAnthropic
    from ...resources.beta.sessions.events import AsyncEvents

__all__ = [
    "SessionToolRunner",
    "DispatchedToolCall",
    "DispatchedToolUseEvent",
    "DispatchedToolResultParams",
    "BetaAnyRunnableTool",
    "MANAGED_AGENTS_BETA",
    "DEFAULT_MAX_IDLE",
    # Re-exported for `anthropic.lib.environments._worker`, which drives the
    # runner as an async context manager inside its own task group.
    "_run_session_tools",
]

# Either sync or async runnable tool — the union the session-side runners
# accept. `Beta`-prefixed for consistency with the released
# `BetaRunnableTool` (sync) / `BetaAsyncRunnableTool` (async) members it
# unions; those two are unchanged.
BetaAnyRunnableTool = Union[BetaRunnableTool, BetaAsyncRunnableTool]

# The two tool-call event kinds the runner dispatches against the local tool
# registry, and the matching result-event params it posts back for each:
#
#   agent.tool_use         -> user.tool_result          (builtin agent_toolset tools)
#   agent.custom_tool_use  -> user.custom_tool_result   (custom, user-defined tools)
#
# `agent.mcp_tool_use` is intentionally absent — MCP tools run server-side and
# the runner never sees a result to post for them.
DispatchedToolUseEvent = Union[BetaManagedAgentsAgentToolUseEvent, BetaManagedAgentsAgentCustomToolUseEvent]
DispatchedToolResultParams = Union[
    BetaManagedAgentsUserToolResultEventParams,
    BetaManagedAgentsUserCustomToolResultEventParams,
]

# anthropic-beta gating Sessions access to self-hosted environments. The Sessions
# resource auto-injects this header on its own requests; this constant is kept
# for the work-item `stop` call the worker issues against the Work resource.
MANAGED_AGENTS_BETA = "managed-agents-2026-04-01"

STREAM_BACKOFF_START = 0.5
STREAM_BACKOFF_CAP = 10.0
# Longer than the timeout of the bash tool, so that bash reports its own timeout.
TOOL_TIMEOUT = 325.0
# Keeps a stopping worker within the time that its item's token has left.
STOPPED_TOOL_TIMEOUT = 150.0
# Cap, in seconds, on the exponential backoff (1s, 2s, 4s, …) between
# tool-result send retries.
SEND_BACKOFF_CAP = 30.0
# Seconds, from its first attempt, that a failing send may delay a runner that is stopping.
SEND_RETRY_WINDOW = 300.0
# For the first attempt. It doubles, because a large body needs longer on a slow link.
REQUEST_TIMEOUT = 15.0
REQUEST_TIMEOUT_CAP = 240.0
# Seconds that the posting of a result may delay a consumer that stopped iterating.
DRAIN_TIMEOUT = 30.0
DEFAULT_MAX_IDLE = 60.0
DEFAULT_MAX_CONCURRENT_CALLS = 1

# The events that `SessionView.apply` acts on, except `session.deleted`, which is only streamed.
HISTORY_EVENT_TYPES: list[BetaManagedAgentsSessionEventType] = [
    "agent.tool_use",
    "agent.custom_tool_use",
    "agent.tool_result",
    "user.tool_result",
    "user.custom_tool_result",
    "user.tool_confirmation",
    "session.status_idle",
    "session.status_running",
    "session.status_rescheduled",
    "session.status_terminated",
    "session.thread_status_running",
    "session.thread_status_rescheduled",
    "session.thread_status_idle",
    "session.thread_status_terminated",
]

REQUEST_ERRORS: tuple[type[Exception], ...] = (*TRANSIENT_ERRORS, TimeoutError)

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class DispatchedToolCall:
    """One tool call observed by `SessionToolRunner`.

    Covers both tool-call event kinds — a builtin `agent.tool_use` and a
    custom `agent.custom_tool_use`. The originating event is in `event`
    (with its input) and the posted-back result in `result`; `name` and
    `tool_use_id` are flat conveniences mirroring `event`.
    """

    event: DispatchedToolUseEvent
    """The full `agent.tool_use` / `agent.custom_tool_use` event the agent
    emitted. The tool input is `event.input`."""

    result: DispatchedToolResultParams | None
    """The result event for the call: `user.tool_result` for an
    `agent.tool_use` call, `user.custom_tool_result` for an
    `agent.custom_tool_use` call. The content is `result["content"]`.

    If the API refused the tool's result, the runner posts an error result with
    the error's message in its place. This is that error result when the API
    accepted it.

    `None` when the tool did not run: the runner does not own the tool name, or
    the call was denied (see `confirmation`)."""

    tool_use_id: str
    """Convenience: the id of the originating tool-call event — the same value
    as `event.id` for both event kinds."""

    name: str
    """Convenience: the tool name — the same value as `event.name`."""

    is_error: bool
    """`result["is_error"]`, or `False` when `result` is `None`."""

    posted: bool = True
    """Whether the API accepted `result`. `False` when `result` is `None`, when
    the API refused it permanently, when the call's thread terminated while the
    tool ran, or when the runner stopped before a send succeeded."""

    confirmation: Literal["allow", "deny"] | None = None
    """The decision on this call, if it needed one.

    `"allow"` — the call required user confirmation (the server evaluated its
    permission to `ask`, e.g. under an `always_ask` policy) and the first
    `user.tool_confirmation` event for it approved it.
    `"deny"` — the user denied it, or the server itself evaluated the
    permission to `deny`; the tool was never executed and nothing was posted
    (`result=None`, `posted=False`, `is_error=False`).
    `None` — the call needed no confirmation."""


def _scoped_client(client: AsyncAnthropic, environment_key: str | None) -> AsyncAnthropic:
    """Build the runner's request client.

    With an environment key, defer to `_copy_client_with_bearer_auth`
    for a Bearer-only sub-client. Without one, layer the helper-telemetry
    header onto the caller's client via `with_options` (parent is not
    mutated).
    """
    if environment_key is not None:
        return _copy_client_with_bearer_auth(client, auth_token=environment_key, helper="session-tool-runner")
    return client.with_options(default_headers=helper_header("session-tool-runner"))


def _to_session_content(
    content: BetaFunctionToolResultType | None,
) -> tuple[list[_SessionContent], Sequence[_SessionContent | BetaContent]]:
    """Bridge Messages-API tool-result content to the narrower Sessions-API content union.

    The two APIs share text/image/document/search_result block shapes but use
    distinct nominal TypedDicts; ToolReference blocks have no Sessions equivalent
    so they are stringified. A tool that returned `None` reads `(no output)`.

    Also returns the content that the tool's span records, in which a
    stringified block stays the block itself.
    """
    if content is None:
        return _to_session_content("(no output)")
    if isinstance(content, str):
        text_only: list[_SessionContent] = [{"type": "text", "text": content or "(no output)"}]
        return text_only, text_only
    out: list[_SessionContent] = []
    recorded: list[_SessionContent | BetaContent] = []
    for block in content:
        kind = block.get("type")
        if kind == "text":
            text = cast("str", block.get("text") or "(no output)")
            out.append({"type": "text", "text": text})
            recorded.append(out[-1])
        elif kind == "search_result":
            # `citations` is required here and optional in Messages.
            out.append(cast("_SessionContent", {"citations": {"enabled": False}, **block}))
            recorded.append(out[-1])
        elif kind in ("image", "document"):
            out.append(cast("_SessionContent", block))
            recorded.append(block)
        else:
            out.append({"type": "text", "text": json.dumps(block)})
            recorded.append(block)
    if not out:
        return _to_session_content("(no output)")
    return out, recorded


def _build_result_event(
    ev: DispatchedToolUseEvent,
    session_content: list[_SessionContent],
    is_error: bool,
) -> DispatchedToolResultParams:
    """Build the result-event params matching `ev`'s tool-call kind.

    A custom tool call (`agent.custom_tool_use`) is answered with a
    `user.custom_tool_result` keyed by `custom_tool_use_id`; a builtin tool
    call (`agent.tool_use`) with a `user.tool_result` keyed by
    `tool_use_id`. Both use the codegen'd event-params TypedDicts.
    """
    if ev.type == "agent.custom_tool_use":
        custom_result: BetaManagedAgentsUserCustomToolResultEventParams = {
            "type": "user.custom_tool_result",
            "custom_tool_use_id": ev.id,
            "is_error": is_error,
            "content": session_content,
        }
        return custom_result
    builtin_result: BetaManagedAgentsUserToolResultEventParams = {
        "type": "user.tool_result",
        "tool_use_id": ev.id,
        "is_error": is_error,
        "content": session_content,
    }
    return builtin_result


class SessionToolRunner:
    """Attach to a managed-agents session and dispatch its tool calls locally.

    The sessions-side counterpart to `client.beta.messages.tool_runner`: an
    async iterable that executes the matching tool from `tools` for each
    `agent.tool_use` or `agent.custom_tool_use` call the session is waiting on,
    posts the matching result event back (`user.tool_result` for a builtin tool
    call, `user.custom_tool_result` for a custom one), and yields one
    `DispatchedToolCall` per call. It reconnects to the event stream with capped
    backoff and works under both `asyncio` and `trio`.

    A call whose `evaluated_permission` is `ask` or unrecognized waits for a
    `user.tool_confirmation`, and runs if the first one is `allow`. A denied call
    is never executed, and is yielded with `confirmation="deny"`.

    Calls run one at a time by default. With a higher `max_concurrent_calls`,
    calls of different session threads run concurrently, so every tool must be
    safe to call concurrently.

    A running async tool is cancelled when the session no longer accepts its
    result, when the runner stops, and after `TOOL_TIMEOUT`, so shield what it
    awaits to clean up.

    Iteration ends when the session terminates or is archived or deleted, when
    the consumer closes the iterator, or when the session has been idle with any
    `stop_reason` but `requires_action` for `max_idle` seconds with no call left
    to run, and each tool's cleanup then runs. It raises the `APIStatusError`
    when the API refuses one of the runner's reads permanently.

    Pass `environment_key` to authenticate the runner's requests with the
    self-hosted environment key (bearered, in place of the client's own API
    key); leave it unset to use the client's own credentials. Any Bearer
    credential that the session endpoints accept works.

    Usage:

    ```py
    from anthropic.lib.tools.agent_toolset import AgentToolContext, beta_agent_toolset_20260401

    async with AgentToolContext(workdir="/workspace") as env:
        async for call in client.beta.sessions.events.tool_runner(
            work.data.id,
            tools=[*beta_agent_toolset_20260401(env), my_tool],
        ):
            print(f"{call.name} -> {'error' if call.is_error else 'ok'}")
    ```
    """

    def __init__(
        self,
        client: AsyncAnthropic,
        session_id: str,
        *,
        tools: Sequence[BetaAnyRunnableTool],
        max_idle: float | None = DEFAULT_MAX_IDLE,
        max_concurrent_calls: int | None = DEFAULT_MAX_CONCURRENT_CALLS,
        environment_key: str | None = None,
        extra_headers: Headers | None = None,
    ) -> None:
        """
        Args:
          client: The async Anthropic client.
          session_id: The managed-agents session to attach to.
          tools: The tools that the runner executes.
          max_idle: Seconds to keep running after the session goes idle with any `stop_reason` but
            `requires_action`, with no call left to run. `None` disables it.
          max_concurrent_calls: How many calls may run at once. Calls run one at a time by default, and the
            calls of one session thread always do. `None` sets no limit. A value below 1 raises `ValueError`.
          environment_key: The Bearer credential of the runner's requests, in place of the client's own.
          extra_headers: Headers to send with each of the runner's requests.
        """
        check_max_concurrent_calls(max_concurrent_calls)
        self.session_id = session_id
        self.tools: Sequence[BetaAnyRunnableTool] = tools
        self.max_idle = max_idle
        self._max_concurrent_calls = max_concurrent_calls
        self._scoped = _scoped_client(client, environment_key)
        self._sessions = rejecting_non_json(self._scoped.beta.sessions)
        self._bearer_scoped = environment_key is not None
        self.extra_headers = extra_headers
        self._events_by_conversation: dict[str, AsyncEvents] = {}
        self._send_retry_window: Callable[[], float] = lambda: SEND_RETRY_WINDOW
        self._is_replaced: Callable[[], bool] = lambda: False
        self._on_idle: Callable[[], Awaitable[None]] = checkpoint
        self._on_yield: Callable[[], Awaitable[None]] = checkpoint
        self._on_call_stopped: Callable[[], Awaitable[None]] = checkpoint

    async def __aiter__(self) -> AsyncIterator[DispatchedToolCall]:
        async with self._run() as calls:
            async for call in calls:
                yield call

    async def until_done(self) -> None:
        """Drive the runner to completion, discarding the per-call observations.

        Named to match `BetaToolRunner.until_done` (and to avoid colliding
        with `EnvironmentWorker.run`, which is a forever-loop): it returns
        once the session ends / goes idle, rather than running until cancelled.
        """
        async for _ in self:
            pass

    @contextlib.asynccontextmanager
    async def _run(self) -> AsyncIterator[AsyncIterator[DispatchedToolCall]]:
        log.info("session tool runner starting session_id=%s", self.session_id)
        # Unbounded, so that a slow consumer never delays a tool.
        send, receive = anyio.create_memory_object_stream[DispatchedToolCall](math.inf)
        exit_stacks = ThreadExitStacks(self.session_id)
        # The task group and cancel scope live in a runner-owned task (`_drive`),
        # never on the consumer's task: a plain `break` finalizes `__aiter__` in
        # a different task, where exiting a consumer-owned scope cancels the
        # caller and raises `RuntimeError`.
        engine_done = anyio.Event()
        engine_error: list[BaseException] = []
        refusal: list[Exception] = []
        consumer_done = anyio.Event()
        drive_scope: list[anyio.CancelScope] = []
        consumer_scope = _current_cancel_scope()
        consumer_task = asyncio.current_task() if sniffio.current_async_library() == "asyncio" else None
        _spawn_detached(
            self._drive(
                send,
                receive,
                exit_stacks,
                engine_done,
                engine_error,
                refusal,
                consumer_done,
                drive_scope,
                consumer_scope,
                consumer_task,
            )
        )
        try:
            yield receive
        finally:
            if drive_scope:
                drive_scope[0].cancel()
            consumer_done.set()
            with anyio.CancelScope(shield=True):
                await engine_done.wait()
                with contextlib.suppress(Exception):
                    await receive.aclose()
            if engine_error:
                raise engine_error[0]
        if refusal:
            raise refusal[0]

    async def _drive(
        self,
        send: MemoryObjectSendStream[DispatchedToolCall],
        receive: anyio.streams.memory.MemoryObjectReceiveStream[DispatchedToolCall],
        exit_stacks: ThreadExitStacks,
        engine_done: anyio.Event,
        engine_error: list[BaseException],
        refusal: list[Exception],
        consumer_done: anyio.Event,
        drive_scope: list[anyio.CancelScope],
        consumer_scope: anyio.CancelScope | None,
        consumer_task: asyncio.Task[object] | None,
    ) -> None:
        """Run the session loop in a task the runner owns."""
        try:
            try:
                with anyio.CancelScope():
                    with send:
                        async with anyio.create_task_group() as tg:
                            drive_scope.append(tg.cancel_scope)
                            run = SessionRun(runner=self, results=send, exit_stacks=exit_stacks, tasks=tg)

                            async def _read() -> None:
                                try:
                                    await run.read_until_stop()
                                except BaseException:
                                    with contextlib.suppress(Exception):
                                        receive.close()
                                    raise

                            async def _watch_consumer_cancel() -> None:
                                while not consumer_done.is_set():
                                    if _is_consumer_cancelled(consumer_scope, consumer_task):
                                        tg.cancel_scope.cancel()
                                        return
                                    await anyio.sleep(0.01)

                            tg.start_soon(_read)
                            if consumer_scope is not None or consumer_task is not None:
                                tg.start_soon(_watch_consumer_cancel)
                            await consumer_done.wait()
                            tg.cancel_scope.cancel()
                        if run.refusal is not None:
                            refusal.append(run.refusal)
            except BaseException as e:
                engine_error.append(e)
            finally:
                with anyio.CancelScope(shield=True):
                    await exit_stacks.close_all()
                    for tool in self.tools:
                        await aclose_runnable_tool(tool)
        finally:
            engine_done.set()

    def _events_for(self, conversation_id: str | None) -> AsyncEvents:
        """The events resource that sends the result of a tool call whose span has `conversation_id`.

        The spans of its requests have the conversation ID of the tool's span. When the client's options
        set none, that is the ID of the call's thread, and a copy of the client that sets it sends the result.
        The copy has the client's other OpenTelemetry options.
        """
        if conversation_id is None or self._scoped._tracer is None or self._scoped._otel.conversation_id:
            return self._sessions.events
        if conversation_id not in self._events_by_conversation:
            open_telemetry: OpenTelemetryOptions = {**self._scoped.open_telemetry, "conversation_id": conversation_id}
            client = (
                copy_scoped_client(self._scoped, open_telemetry=open_telemetry)
                if self._bearer_scoped
                else self._scoped.with_options(open_telemetry=open_telemetry)
            )
            self._events_by_conversation[conversation_id] = rejecting_non_json(client.beta.sessions.events)
        return self._events_by_conversation[conversation_id]


class SessionRun:
    def __init__(
        self,
        *,
        runner: SessionToolRunner,
        results: MemoryObjectSendStream[DispatchedToolCall],
        exit_stacks: ThreadExitStacks,
        tasks: TaskGroup,
    ) -> None:
        self.refusal: Exception | None = None
        """The error of a read that the API refused permanently."""

        self._runner = runner
        self._results = results
        self._exit_stacks = exit_stacks
        self._tasks = tasks
        self._tools = tool_registry(runner.tools)
        self._view = SessionView({})
        self._running = RunningCalls(limit=runner._max_concurrent_calls, tasks=tasks, after_each=self._act_on_view)
        self._countdown = IdleCountdown(runner.max_idle)
        self._reconnect_delay = STREAM_BACKOFF_START
        self._stopping = anyio.Event()

        self._sync_tool_limiter = anyio.CapacityLimiter(math.inf) if runner._max_concurrent_calls != 1 else None
        """Sync tools could use up the default limiter, and the wait for it would count toward `TOOL_TIMEOUT`."""

        self._is_connected = False

        self._connection_attempts = itertools.count()
        """Counts from the last connection that read the history."""

        self._handled: set[str] = set()
        self._held: set[str] = set()

    async def read_until_stop(self) -> None:
        try:
            async with contextlib.AsyncExitStack() as connection:
                try:
                    while await self._read_connection(connection) == "reconnect":
                        await connection.aclose()
                        await anyio.sleep(jitter(self._reconnect_delay / 2, self._reconnect_delay))
                        self._reconnect_delay = min(self._reconnect_delay * 2, STREAM_BACKOFF_CAP)
                finally:
                    # Before the stream closes, because a call could start while it does.
                    self._stopping.set()
                    self._running.cancel_tools_if(lambda _: True)
                    self._running.limit_tools_to(STOPPED_TOOL_TIMEOUT)
            await self._running.wait_for_all()
            self._results.close()
        finally:
            # Calls are still running only if the consumer is gone.
            self._running.limit_posts_to(0 if self._runner._is_replaced() else DRAIN_TIMEOUT)

    async def _read_connection(self, connection: contextlib.AsyncExitStack) -> Literal["reconnect", "stop"]:
        runner = self._runner
        sessions = runner._sessions
        timeout = request_timeout(next(self._connection_attempts))
        try:
            # The stream opens first, so an event that is too new for the history arrives on the stream.
            with anyio.fail_after(timeout):
                stream = await sessions.events.stream(runner.session_id, extra_headers=runner.extra_headers)
            connection.push_async_callback(stream.close)
            reads_began = anyio.current_time()
            # API ISSUE: archiving a session adds no event to its history, so only the status shows it. The
            # status comes first: a thread that was running then may have made a call by the time it is idle.
            session = await sessions.retrieve(runner.session_id, extra_headers=runner.extra_headers, timeout=timeout)
            view = self._view.without_events()
            async for ev in sessions.events.list(
                runner.session_id,
                limit=1000,
                types=HISTORY_EVENT_TYPES,
                extra_headers=runner.extra_headers,
                timeout=timeout,
            ):
                view.apply(ev)

            if view.ended or session.status == "terminated":
                log.info("session terminated")
                return "stop"
            # API ISSUE: the newest status event can be an idle while a subagent is still running.
            if session.status != "idle":
                self._countdown.record_activity()

            self._view = view
            self._is_connected = True
            self._connection_attempts = itertools.count()
            return await self._read_stream(stream, reads_began, idle=session.status == "idle")
        except REQUEST_ERRORS as e:
            if is_fatal_status_error(e):
                log.error("reading the session failed permanently session_id=%s error=%s", runner.session_id, e)
                self.refusal = e
                return "stop"
            log.warning(
                "reading the session failed, reconnecting session_id=%s backoff=%.1fs error=%s: %s",
                runner.session_id,
                self._reconnect_delay,
                type(e).__name__,
                e,
            )
            return "reconnect"
        finally:
            self._is_connected = False

    async def _read_stream(
        self, stream: AsyncStream[BetaManagedAgentsStreamSessionEvents], reads_began: float, *, idle: bool
    ) -> Literal["reconnect", "stop"]:
        with self._countdown.new_cancel_scope():
            self._act_on_view()
            # Only reads that began after the countdown ended can confirm that the session is still idle.
            if self._countdown.ended_by(reads_began):
                log.info("session idle after its turn ended; stopping max_idle=%ss", self._countdown.max_idle)
                return "stop"
            if idle and not self._running.threads():
                self._tasks.start_soon(self._runner._on_idle)

            async for ev in stream:
                self._reconnect_delay = STREAM_BACKOFF_START
                self._view.apply(ev)
                if self._view.ended:
                    log.info("session terminated")
                    return "stop"
                self._act_on_view()
                if ev.type == "session.status_idle" and not self._running.threads():
                    self._tasks.start_soon(self._runner._on_idle)
        return "reconnect"

    def _act_on_view(self) -> None:
        if self._stopping.is_set():
            return

        for call in self._view.unconfirmed_calls():
            if call.id not in self._held:
                self._held.add(call.id)
                log.info("tool call awaiting confirmation; holding tool=%s tool_use_id=%s", call.name, call.id)

        for call, confirmation in self._view.allowed_or_denied_calls():
            if call.id in self._handled:
                continue
            tool = self._tools.get(call.name)
            if confirmation == "deny" or tool is None:
                log.info("not executing tool tool=%s tool_use_id=%s confirmation=%s", call.name, call.id, confirmation)
                self._handled.add(call.id)
                self._yield(call, confirmation, sent=None)
            elif self._is_connected and not self._view.is_behind_unanswered_call(call, self._tools):
                run = functools.partial(self._run_call, call, tool, confirmation)
                self._running.try_start(call, run)

        self._running.cancel_tools_if(self._view.is_resolved)
        self._exit_stacks.close_soon_if(
            lambda thread: self._view.has_terminated(thread) and thread not in self._running.threads(), self._tasks
        )
        self._countdown.count_from(self._view.idle_since if not self._running.threads() else None)

    async def _run_call(
        self,
        call: DispatchedToolUseEvent,
        tool: BetaAnyRunnableTool,
        confirmation: Literal["allow"] | None,
        running: RunningCall,
    ) -> None:
        # Lets the events read together with the call resolve or deny it, and a cancelled consumer cancel this task.
        await checkpoint()
        if self._stopping.is_set() or running.tool_scope.cancel_called:
            return
        if call.id in self._handled or not self._view.is_waiting_on(call.id):
            return

        self._handled.add(call.id)
        self._exit_stacks.set_current(call.session_thread_id)
        # An event of the primary thread names no thread.
        conversation_id = call.session_thread_id or self._view.primary_thread_id
        with anyio.CancelScope(shield=True):
            result = await self._execute(call, tool, conversation_id, running)
            sent = result, False
            if self._view.has_terminated(call.session_thread_id):
                log.info("thread terminated; not posting the result tool=%s tool_use_id=%s", call.name, call.id)
            else:
                poster = ResultPoster(
                    runner=self._runner, call=call, conversation_id=conversation_id, stopping=self._stopping
                )
                with anyio.move_on_after(running.post_timeout) as running.post_scope:
                    sent = await poster.post(result)
            self._yield(call, confirmation, sent=sent)
        if running.post_scope.cancelled_caught and not self._runner._is_replaced():
            log.warning(
                "drain timeout exceeded; results may not have been posted session_id=%s", self._runner.session_id
            )
        self._countdown.record_activity()

    async def _execute(
        self,
        call: DispatchedToolUseEvent,
        tool: BetaAnyRunnableTool,
        conversation_id: str | None,
        running: RunningCall,
    ) -> DispatchedToolResultParams:
        log.info("executing tool tool=%s tool_use_id=%s", call.name, call.id)
        input_ = dict(call.input)
        with tool_use_span(
            self._runner._scoped,
            tool,
            tool_use_id=call.id,
            tool_name=call.name,
            input=input_,
            # The event types do not declare the field yet, so it is read as an event that has it gives it.
            toolset_name=getattr(call, "toolset_name", None),
            agent_tool=call.type == "agent.tool_use",
            session_id=self._runner.session_id,
            session_thread_id=call.session_thread_id,
            conversation_id=conversation_id,
        ) as span:
            result, span.content = await self._call_tool(tool, call, input_, running)
            if not (result.get("is_error") and running.tool_scope.cancel_called):
                span.result = result
        return result

    async def _call_tool(
        self,
        tool: BetaAnyRunnableTool,
        ev: DispatchedToolUseEvent,
        input_: dict[str, object],
        running: RunningCall,
    ) -> tuple[DispatchedToolResultParams, Sequence[_SessionContent | BetaContent]]:
        """Also returns the result's content as the tool's span records it."""
        content: BetaFunctionToolResultType | None = None  # a tool may return None whatever its annotation says
        is_error = True
        # A thread cannot be stopped, so only the timeout ends the wait for a sync tool.
        running.timeout.shield = isinstance(tool, _SYNC_RUNNABLES)
        try:
            with running.tool_scope, running.timeout:
                content = tool_result_content(await run_runnable_tool(tool, input_, limiter=self._sync_tool_limiter))
                is_error = False
        except ToolError as e:
            content = tool_error_content(e)
        except Exception as e:
            log.exception("tool %s raised", ev.name)
            content = tool_error_content(e)

        if running.timeout.cancel_called and not running.tool_scope.cancel_called:
            content, is_error = f"tool {ev.name!r} timed out", True
            await self._runner._on_call_stopped()
        elif is_error and running.tool_scope.cancel_called:
            content = f"tool {ev.name!r} was stopped, and may have already done some or all of its work"
            await self._runner._on_call_stopped()

        try:
            session_content, recorded = _to_session_content(content)
        except Exception:
            content, is_error = f"tool {ev.name!r} returned neither a string nor content blocks", True
            session_content, recorded = _to_session_content(content)
        return _build_result_event(ev, session_content, is_error), recorded

    def _yield(
        self,
        call: DispatchedToolUseEvent,
        confirmation: Literal["allow", "deny"] | None,
        *,
        sent: tuple[DispatchedToolResultParams, bool] | None,
    ) -> None:
        result, posted = sent or (None, False)
        with contextlib.suppress(anyio.BrokenResourceError):
            self._results.send_nowait(
                DispatchedToolCall(
                    event=call,
                    result=result,
                    tool_use_id=call.id,
                    name=call.name,
                    is_error=result is not None and result.get("is_error") is True,
                    posted=posted,
                    confirmation=confirmation,
                )
            )
            self._tasks.start_soon(self._runner._on_yield)


class SessionView:
    def __init__(self, seen_before: Mapping[str, float]) -> None:
        self.primary_thread_id: str | None = None
        """Only the primary thread exists at the history's first thread status event."""

        self.idle_since: float | None = None
        """When the idle that ended the turn, or a later idle or termination of a thread, was first read.

        `None` unless the newest session status is an idle that ends the turn.
        """

        self.ended = False

        self._terminated: dict[str | None, bool] = {}
        """For each thread with a status, whether its newest one is a termination."""

        self._seen_before = seen_before

        self._seen_at: dict[str, float] = {}
        """When each event was first read, for this view or the ones before it."""

        self._calls: dict[str, TrackedCall] = {}

    def without_events(self) -> SessionView:
        return SessionView(self._seen_at)

    def is_waiting_on(self, id: str) -> bool:
        call = self._calls.get(id)
        return call is not None and call.is_waited_on()

    def is_resolved(self, id: str) -> bool:
        """Whether the session no longer accepts a result for a call that was read."""
        call = self._calls.get(id)
        return call is None or call.thread_stop_reason not in (None, "retries_exhausted")

    def has_terminated(self, thread: str | None) -> bool:
        """Late input can make a terminated thread run again."""
        return self._terminated.get(thread, False)

    def is_behind_unanswered_call(self, event: DispatchedToolUseEvent, tools: Container[str]) -> bool:
        # A thread that sends no status events never shows that the earlier call stopped waiting.
        if event.session_thread_id is not None and event.session_thread_id not in self._terminated:
            return False
        call = self._calls[event.id]
        return any(
            earlier.is_unanswered(event.session_thread_id, tools)
            # The earlier call may never get a result, so an idle that lists only the later one ends the wait.
            and earlier.listed_at >= call.listed_at
            for earlier in itertools.takewhile(lambda earlier: earlier is not call, self._calls.values())
        )

    def allowed_or_denied_calls(self) -> Iterator[tuple[DispatchedToolUseEvent, Literal["allow", "deny"] | None]]:
        """Oldest first."""
        for call in self._calls.values():
            event = call.event
            if event is None or self.has_terminated(event.session_thread_id):
                continue
            if call.is_denied():
                yield event, "deny"
            elif call.is_waited_on() and not call.is_unconfirmed():
                yield event, call.confirmation

    def unconfirmed_calls(self) -> list[DispatchedToolUseEvent]:
        return [c.event for c in self._calls.values() if c.event and c.is_waited_on() and c.is_unconfirmed()]

    def apply(self, ev: BetaManagedAgentsSessionEvent | BetaManagedAgentsStreamSessionEvents) -> None:
        if ev.type == "event_start" or ev.type == "event_delta" or ev.id in self._seen_at:
            return
        self._seen_at[ev.id] = seen_at = self._seen_before.get(ev.id, anyio.current_time())

        match ev.type:
            case "agent.tool_use" | "agent.custom_tool_use":
                self._apply_call(ev)
            case "user.tool_result" | "agent.tool_result":
                self._apply_result(ev.tool_use_id)
            case "user.custom_tool_result":
                self._apply_result(ev.custom_tool_use_id)
            case "user.tool_confirmation":
                for call in self._calls_among([ev.tool_use_id]):
                    call.confirmation = call.confirmation or ("allow" if ev.result == "allow" else "deny")
            case "session.status_terminated" | "session.deleted":
                self.ended = True
            case "session.status_idle":
                self._apply_session_idle(ev, seen_at)
            case "session.thread_status_running" | "session.thread_status_rescheduled":
                self._apply_thread_status(ev.session_thread_id, terminated=False)
            case "session.thread_status_idle" | "session.thread_status_terminated":
                self._apply_thread_status(
                    ev.session_thread_id, terminated=ev.type == "session.thread_status_terminated"
                )
                self._apply_thread_idle_or_terminated(ev, seen_at)
            case _:
                if ev.type.startswith("session.status_"):
                    self.idle_since = None

    def _apply_call(self, ev: DispatchedToolUseEvent) -> None:
        # Moved to the end, so that the calls stay in the order of their events.
        call = self._calls[ev.id] = self._calls.pop(ev.id, None) or TrackedCall()
        call.event = ev
        # A custom call runs only once an idle lists it: the server never lists one it refused.
        if ev.session_thread_id or evaluated_permission(ev):
            call.session_waits = True

    def _apply_result(self, id: str) -> None:
        # A denied call is kept, because it is yielded even when its result is read together with the denial.
        if id in self._calls and not self._calls[id].is_denied():
            del self._calls[id]

    def _apply_session_idle(self, ev: BetaManagedAgentsSessionStatusIdleEvent, seen_at: float) -> None:
        if ev.stop_reason.type == "requires_action":
            self.idle_since = None
            self._apply_listed(ev.stop_reason.event_ids)
            return

        self.idle_since = seen_at
        # After `retries_exhausted` the session still accepts the results of the calls it was waiting on.
        for call in self._calls.values():
            call.session_waits = ev.stop_reason.type == "retries_exhausted" and call.session_waits is True

    def _apply_thread_status(self, thread: str, *, terminated: bool) -> None:
        self.primary_thread_id = self.primary_thread_id or thread
        self._terminated[thread] = terminated

    def _apply_thread_idle_or_terminated(
        self,
        ev: BetaManagedAgentsSessionThreadStatusIdleEvent | BetaManagedAgentsSessionThreadStatusTerminatedEvent,
        seen_at: float,
    ) -> None:
        # This can make the primary thread run again, so the countdown starts over.
        if self.idle_since is not None:
            self.idle_since = max(self.idle_since, seen_at)

        # A subagent's results stay on its own thread, so its idle is the sign, even over a later session idle.
        stop_reason = ev.stop_reason.type if ev.type == "session.thread_status_idle" else ev.type
        for call in self._calls.values():
            if call.event is not None and call.event.session_thread_id == ev.session_thread_id:
                call.thread_stop_reason = stop_reason
        if ev.type == "session.thread_status_idle" and ev.stop_reason.type == "requires_action":
            for call in self._apply_listed(ev.stop_reason.event_ids):
                call.thread_stop_reason = None

    def _apply_listed(self, ids: Sequence[str]) -> list[TrackedCall]:
        calls = self._calls_among(ids)
        for call in calls:
            call.session_waits = True
            call.listed_at = len(self._seen_at)
        return calls

    def _calls_among(self, ids: Sequence[str]) -> list[TrackedCall]:
        """A new ID can be that of a later call."""
        return [self._calls.setdefault(id, TrackedCall()) for id in ids if id in self._calls or id not in self._seen_at]


class TrackedCall(BaseModel):
    event: DispatchedToolUseEvent | None = None
    """The stream can deliver the events that refer to a call before the call."""

    session_waits: bool | None = None
    """Whether the call was made or listed by an idle since the session last ended a turn. `None` until that shows."""

    listed_at: int = 0
    """How many events were read when an idle last listed the call."""

    thread_stop_reason: str | None = None
    """`None` unless the call is a subagent's, and the latest idle or termination of its thread does not list it."""

    confirmation: Literal["allow", "deny"] | None = None
    """The result of the first confirmation. An unknown result counts as `deny`."""

    def is_waited_on(self) -> bool:
        return self.session_waits is True and self.thread_stop_reason is None

    def is_denied(self) -> bool:
        return self.event is not None and "deny" in (evaluated_permission(self.event), self.confirmation)

    def is_unconfirmed(self) -> bool:
        return self.confirmation is None and evaluated_permission(self.event) not in (None, "allow", "deny")

    def is_unanswered(self, thread: str | None, tools: Container[str]) -> bool:
        """The session can hold back the result of any other call until the later calls have theirs."""
        if self.event is None or self.event.session_thread_id != thread or self.event.name not in tools:
            return False
        return not self.is_denied() and (self.session_waits is None or (self.is_waited_on() and self.is_unconfirmed()))


def evaluated_permission(event: DispatchedToolUseEvent | None) -> str | None:
    # `agent.custom_tool_use` does not declare the field. It is enforced if it ever has it.
    return getattr(event, "evaluated_permission", None)


class RunningCall:
    def __init__(self, id: str) -> None:
        self.id = id
        self.tool_scope = anyio.CancelScope()
        self.timeout = anyio.move_on_after(TOOL_TIMEOUT)
        self.post_scope = anyio.CancelScope()
        self.post_timeout = math.inf


class RunningCalls:
    """One call for each session thread."""

    def __init__(self, *, limit: int | None, tasks: TaskGroup, after_each: Callable[[], None]) -> None:
        self._limit = math.inf if limit is None else limit
        self._tasks = tasks
        self._after_each = after_each
        self._finished = anyio.Event()

        self._by_thread: dict[str | None, RunningCall] = {}
        """`None` is the primary thread."""

    def threads(self) -> Set[str | None]:
        return self._by_thread.keys()

    def try_start(self, call: DispatchedToolUseEvent, run: Callable[[RunningCall], Awaitable[None]]) -> None:
        thread = call.session_thread_id
        if len(self._by_thread) < self._limit and thread not in self._by_thread:
            self._by_thread[thread] = RunningCall(call.id)
            self._tasks.start_soon(self._run, thread, run)

    def cancel_tools_if(self, condition: Callable[[str], bool]) -> None:
        for call in self._by_thread.values():
            if condition(call.id) and not call.timeout.cancel_called:
                call.tool_scope.cancel()

    def limit_tools_to(self, seconds: float) -> None:
        for call in self._by_thread.values():
            call.timeout.deadline = min(call.timeout.deadline, anyio.current_time() + seconds)

    def limit_posts_to(self, seconds: float) -> None:
        """Counts from now for a post that has begun, and from its start for a later one."""
        for call in self._by_thread.values():
            call.post_timeout = seconds
            call.post_scope.deadline = anyio.current_time() + seconds

    async def wait_for_all(self) -> None:
        """Returns once no call is running. It never returns after a call raised."""
        while self._by_thread:
            self._finished = anyio.Event()
            await self._finished.wait()

    async def _run(self, thread: str | None, run: Callable[[RunningCall], Awaitable[None]]) -> None:
        await run(self._by_thread[thread])
        del self._by_thread[thread]
        self._finished.set()
        self._after_each()


class ThreadExitStacks:
    def __init__(self, session_id: str) -> None:
        self._session_id = session_id
        self._exit_stacks: dict[str | None, contextlib.AsyncExitStack[bool | None]] = {}

    def set_current(self, thread: str | None) -> None:
        exit_stack = self._exit_stacks.setdefault(thread, contextlib.AsyncExitStack())
        current_session_thread.set(SessionThread((self._session_id, thread), exit_stack))

    def close_soon_if(self, condition: Callable[[str | None], bool], tasks: TaskGroup) -> None:
        for thread in list(filter(condition, self._exit_stacks)):
            tasks.start_soon(self._close, self._exit_stacks.pop(thread))

    async def close_all(self) -> None:
        for exit_stack in self._exit_stacks.values():
            await self._close(exit_stack)

    async def _close(self, exit_stack: contextlib.AsyncExitStack[bool | None]) -> None:
        with anyio.CancelScope(shield=True):
            await aclose_runnable_tool(exit_stack)


class IdleCountdown:
    def __init__(self, max_idle: float | None) -> None:
        self.max_idle = max_idle

        self._active_at = anyio.current_time()
        self._scope = anyio.CancelScope()

    def new_cancel_scope(self) -> anyio.CancelScope:
        """The end of the countdown cancels it."""
        self._scope = anyio.CancelScope()
        return self._scope

    def record_activity(self) -> None:
        self._active_at = anyio.current_time()

    def count_from(self, idle_since: float | None) -> None:
        if idle_since is None or self.max_idle is None:
            self._scope.deadline = math.inf
        else:
            self._scope.deadline = max(idle_since, self._active_at) + self.max_idle

    def ended_by(self, time: float) -> bool:
        return self._scope.deadline <= time


class ResultPoster:
    """All its sends share one backoff and one retry window."""

    def __init__(
        self,
        *,
        runner: SessionToolRunner,
        call: DispatchedToolUseEvent,
        conversation_id: str | None,
        stopping: anyio.Event,
    ) -> None:
        self._runner = runner
        self._call = call
        self._events = runner._events_for(conversation_id)
        self._stopping = stopping
        self._began_at = anyio.current_time()
        self._attempts = itertools.count()

    async def post(self, result: DispatchedToolResultParams) -> tuple[DispatchedToolResultParams, bool]:
        """Returns `result`, or the error result that the API accepted in its place, and whether it was accepted."""
        failure = await self._send(result)
        if failure is None:
            return result, True

        # The call stays open after a refusal, so it needs a result.
        if isinstance(failure, APIStatusError) and failure.status_code in (400, 413):
            text = f"The API refused the result of tool {self._call.name!r}: {failure.message}"
            error_result = _build_result_event(self._call, [{"type": "text", "text": text}], True)
            if await self._send(error_result) is None:
                return error_result, True

        log.error("failed to send tool result session_id=%s tool_use_id=%s", self._runner.session_id, self._call.id)
        return result, False

    async def _send(self, result: DispatchedToolResultParams) -> Exception | None:
        runner = self._runner
        while not runner._is_replaced():
            attempt = next(self._attempts)
            try:
                with anyio.fail_after(request_timeout(attempt)):
                    await self._events.send(runner.session_id, events=[result], extra_headers=runner.extra_headers)
                return None
            except REQUEST_ERRORS as e:
                log.warning(
                    "tool result send failed session_id=%s tool_use_id=%s error=%r", runner.session_id, self._call.id, e
                )
                if is_fatal_status_error(e) or not await self._wait_to_retry(attempt):
                    return e
        return TimeoutError()

    async def _wait_to_retry(self, attempt: int) -> bool:
        delay = backoff(attempt, cap=SEND_BACKOFF_CAP)
        with anyio.move_on_after(jitter(delay / 2, delay)):
            # Only a stopping run stops retrying, after a last attempt at the end of the window.
            await self._stopping.wait()
            window_end = self._began_at + self._runner._send_retry_window()
            if anyio.current_time() >= window_end:
                return False
            await anyio.sleep_until(window_end)
        return True


def request_timeout(attempt: int) -> float:
    return REQUEST_TIMEOUT * backoff(attempt, cap=REQUEST_TIMEOUT_CAP / REQUEST_TIMEOUT)


def check_max_concurrent_calls(value: int | None) -> None:
    if value is not None and value < 1:
        raise ValueError(f"max_concurrent_calls must be at least 1, or None for no limit (got {value})")


def _current_cancel_scope() -> anyio.CancelScope | None:
    with anyio.CancelScope() as probe:
        pass
    return getattr(probe, "_parent_scope", None)


def _is_consumer_cancelled(
    scope: anyio.CancelScope | None,
    task: asyncio.Task[object] | None,
) -> bool:
    if task is not None and task.cancelling() > 0:
        return True
    while scope is not None:
        if scope.cancel_called:
            return True
        if scope.shield:
            return False
        scope = getattr(scope, "_parent_scope", None)
    return False


async def _run_coroutine(coro: Coroutine[object, object, None]) -> None:
    await coro


def _spawn_detached(coro: Coroutine[object, object, None]) -> None:
    """Start `coro` as a task that does not share the caller's cancel scope."""
    if sniffio.current_async_library() == "trio":
        import importlib

        trio = cast(Any, importlib.import_module("trio"))
        trio.lowlevel.spawn_system_task(_run_coroutine, coro)
    else:
        asyncio.get_running_loop().create_task(coro)


@contextlib.asynccontextmanager
async def _run_session_tools(
    client: AsyncAnthropic,
    session_id: str,
    *,
    tools: Sequence[BetaAnyRunnableTool],
    max_idle: float | None = DEFAULT_MAX_IDLE,
    max_concurrent_calls: int | None = DEFAULT_MAX_CONCURRENT_CALLS,
    environment_key: str | None = None,
    extra_headers: Headers | None = None,
    send_retry_window: Callable[[], float] = lambda: SEND_RETRY_WINDOW,
    is_replaced: Callable[[], bool] = lambda: False,
    on_idle: Callable[[], Awaitable[None]] = checkpoint,
    on_yield: Callable[[], Awaitable[None]] = checkpoint,
    on_call_stopped: Callable[[], Awaitable[None]] = checkpoint,
) -> AsyncIterator[AsyncIterator[DispatchedToolCall]]:
    """Internal: drive a `SessionToolRunner` as an async context manager.

    No result is posted once `is_replaced` is true. `on_idle` and `on_yield` run in tasks that end with the runner.
    `on_call_stopped` is awaited after a tool was stopped or timed out, before its result is posted.
    """
    runner = SessionToolRunner(
        client,
        session_id,
        tools=tools,
        max_idle=max_idle,
        max_concurrent_calls=max_concurrent_calls,
        environment_key=environment_key,
        extra_headers=extra_headers,
    )
    runner._send_retry_window = send_retry_window
    runner._is_replaced = is_replaced
    runner._on_idle = on_idle
    runner._on_yield = on_yield
    runner._on_call_stopped = on_call_stopped
    async with runner._run() as calls:
        yield calls
