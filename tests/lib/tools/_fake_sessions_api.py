"""A fake Sessions API for one session, and `run`, which tests a runner against a schedule of server actions.

The fake writes only event sequences and responses that the API can produce. A schedule is a list of steps
`(seconds, action, *args)`, where `action` names a method of `FakeSession`. Steps at time 0 happen before the runner
attaches. The runner calls the fake through a real `AsyncAnthropic`, on a virtual clock.
"""

from __future__ import annotations

import json
import math
import asyncio
import itertools
import selectors
import threading
import contextlib
from typing import Any
from unittest import mock
from collections import deque
from dataclasses import field, dataclass
from collections.abc import Callable, Iterable, Sequence, Awaitable, AsyncIterator
from typing_extensions import override

import anyio
import httpx2
import pytest
from anyio.lowlevel import checkpoint

from anthropic import AnthropicError, APIStatusError, AsyncAnthropic
from anthropic.lib.tools import (
    ToolError,
    BetaBuiltinFunctionTool,
    BetaFunctionToolResultType,
    BetaAsyncBuiltinFunctionTool,
)
from anthropic.types.beta import BetaToolParam
from anthropic.lib.environments import SessionToolRunner, DispatchedToolCall

PRIMARY, CHILD, GRADER = "sthr_primary", "sthr_child", "sthr_grader"
"""The grader is a thread whose calls reach the session's log while its status events never do."""

MIN_LATENCY = 2.0**-10
"""Every response and stream event takes this long, so that nothing the runner does happens at the time of a step."""

TOOL_OVERHEAD = MIN_LATENCY / 64
"""What a call of `default_tools` takes on top of its `seconds`."""

MAX_BODY = 20_000
STREAM_INACTIVITY_LIMIT = 600.0
IMAGE = {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "QUJD"}}
MCP = {"type": "agent.mcp_tool_use", "mcp_server_name": "server"}

Event = dict[str, Any]
Step = tuple[Any, ...]


@dataclass(frozen=True)
class Call:
    id: str

    name: str = "bash"

    thread: str = PRIMARY

    custom: bool = False

    permission: str = "allow"
    """The event of a custom call can leave it out."""

    by_server: bool = False
    """The server runs the call, so no client may post its result."""

    seconds: float = 0

    output: str = "ok"
    """`ok`, `raise`, `error_image` (the API refuses it) or `huge` (too large)."""

    extra: Event | None = None

    def _repr_pretty_(self, printer: Any, _cycle: bool) -> None:
        changed = (f"{k}={v!r}" for k, v in vars(self).items() if v != getattr(Call, k, None))
        printer.text(f"Call({', '.join(changed)})")


@dataclass
class CallState:
    call: Call

    shown_permission: str | None

    resolved: bool = False
    """A result sent now is ignored."""

    confirmed: bool = False

    confirmations: list[Event] = field(default_factory=list[Event])

    results: set[str] = field(default_factory=set[str])

    listed_by: set[str] = field(default_factory=set[str])

    wait_ended_by: set[str] = field(default_factory=set[str])
    """The status events that show that the session or the call's thread no longer waits on it."""


@dataclass
class Thread:
    status: str = "new"

    batch: list[str] = field(default_factory=list[str])
    """The calls of the latest model response that the thread has not finished with."""

    stop_reason: str = "end_turn"


@dataclass(frozen=True)
class Request:
    at: float
    kind: str
    status: int | str
    http: httpx2.Request


@dataclass(frozen=True)
class Post:
    at: float
    events: list[Event]
    status: int | str


@dataclass
class Trace:
    """Times are seconds since the runner attached."""

    steps: list[Step] = field(default_factory=list[Step])

    starts: list[tuple[float, str]] = field(default_factory=list[tuple[float, str]])

    tool_ends: dict[str, tuple[float, str]] = field(default_factory=dict[str, tuple[float, str]])

    requests: list[Request] = field(default_factory=list[Request])

    posts: list[Post] = field(default_factory=list[Post])

    yields: list[tuple[float, DispatchedToolCall]] = field(default_factory=list[tuple[float, DispatchedToolCall]])

    closes: list[float] = field(default_factory=list[float])

    ended: float | None = None

    error: APIStatusError | None = None

    cancelled: float | None = None

    exited: float = math.inf

    @property
    def started(self) -> list[str]:
        return [id for _, id in self.starts]

    @property
    def started_at(self) -> list[tuple[float, str]]:
        return [(round(at, 1), id) for at, id in self.starts]

    @property
    def calls(self) -> list[DispatchedToolCall]:
        return [call for _, call in self.yields]

    @property
    def yielded(self) -> list[str]:
        return [call.tool_use_id for call in self.calls]

    @property
    def yielded_at(self) -> list[tuple[float, str]]:
        return [(round(at, 1), call.tool_use_id) for at, call in self.yields]

    @property
    def kinds(self) -> list[str]:
        return [request.kind for request in self.requests]

    def times(self, kind: str) -> list[float]:
        return [request.at for request in self.requests if request.kind == kind]

    def statuses(self, kind: str) -> list[int | str]:
        return [request.status for request in self.requests if request.kind == kind]

    def texts_sent(self, id: str) -> list[str]:
        return [post.events[0]["content"][0]["text"] for post in self.posts if target(post.events[0]) == id]

    def headers(self, name: str) -> list[str | None]:
        return [request.http.headers.get(name) for request in self.requests]


class Disabled(Exception):
    """The API cannot take this action in this state."""


def require(condition: object) -> None:
    if not condition:
        raise Disabled


class Connection(httpx2.AsyncByteStream):
    def __init__(self, session: FakeSession) -> None:
        self.session = session
        self.delivered: set[str] = set()
        self.session_status = ""
        self.retrieved_at = self.listed_at = self.closed_at = math.inf
        self.listed: list[Event] = []
        self.filtered_out: set[str] = set()
        self.paged_at: dict[str, float] = {}
        self.in_order = True
        self.streamed = self.ended = False
        self.queue: deque[Event | str] = deque()
        self.pushed = anyio.Event()

    def push(self, *items: Event | str) -> None:
        self.queue.extend(items)
        self.pushed.set()

    @override
    async def __aiter__(self) -> AsyncIterator[bytes]:
        yield b": connected\n\n"
        chunk, received = b"", self.session.in_one_chunk and bool(self.queue)
        while True:
            with anyio.move_on_after(STREAM_INACTIVITY_LIMIT):
                while not self.queue:
                    await self.pushed.wait()
                    self.pushed = anyio.Event()
            if not received:
                await anyio.sleep(MIN_LATENCY)
            item = self.queue.popleft() if self.queue else "eof"
            self.ended = isinstance(item, str)
            if item == "eof":
                return
            if item == "reset":
                raise httpx2.ReadError("connection reset")
            if item == "bug":
                raise AnthropicError("bug")
            if isinstance(item, str):
                yield b'event: error\ndata: {"type":"error","error":{"type":"api_error","message":"failed"}}\n\n'
                return
            self.streamed = True
            self.delivered.add(item["id"])
            # The history can have shown a later status than this one, which it left out.
            if item["id"] in self.filtered_out and item["type"].startswith("session.status_"):
                self.in_order = False
            self.session.first_seen.setdefault(item["id"], self.session.now())
            self.session.record_must_stop(item["type"] in ("session.status_terminated", "session.deleted"))
            chunk += f"event: {item['type']}\ndata: {json.dumps(item)}\n\n".encode()
            if not (self.session.in_one_chunk and self.queue and isinstance(self.queue[0], dict)):
                yield chunk
                chunk, received = b"", False

    @override
    async def aclose(self) -> None:
        if self in self.session.streams:
            self.session.streams.remove(self)
            self.session.on_close(self)
            self.closed_at = self.session.now()
            self.session.trace.closes.append(self.closed_at)
            # Closing a socket takes more than one iteration of the event loop.
            await checkpoint()
            await checkpoint()


class FakeSession:
    def __init__(
        self,
        *,
        latency: float,
        page_size: int,
        custom_permissions: bool,
        lists_pending: bool,
        self_hosted: bool,
        async_tools: str | None = None,
    ) -> None:
        self.latency, self.page_size = latency, page_size

        self.custom_permissions = custom_permissions
        """Whether the events of custom calls show a permission."""

        self.lists_pending = lists_pending
        """The list can leave pending input out."""

        self.self_hosted = self_hosted
        """A thread idles only for a confirmation or a custom call, and the server's results come after the clients'."""

        self.async_tools = async_tools
        """The `async_tools.type` of the session. With `enabled`, a thread other than the grader makes calls and takes
        input while other calls are open, and idles only once the server has nothing left to do."""

        self.trace = Trace()
        self.log: list[Event] = []
        self.pending: list[Event] = []
        self.calls: dict[str, CallState] = {}
        self.threads = {PRIMARY: Thread(), CHILD: Thread(), GRADER: Thread()}
        self.state = "live"
        self.in_one_chunk = False
        self.retrieved_status: str | None = None
        self.streams: list[Connection] = []
        self.view: Connection | None = None
        """The latest connection whose history was read to the end."""

        self.first_seen: dict[str, float] = {}
        self.active_at = 0.0
        """When the history was last read to the end after the session was retrieved with a status other than idle."""

        self.must_stop_at = math.inf
        """When the runner read that the session ended, or a read of it was refused permanently."""

        self.on_close: Callable[[Connection], None] = lambda _: None

        self._newest: Connection | None = None
        self._start = anyio.current_time()
        self._ids = itertools.count()
        self._appends: list[list[Event]] = []
        self._session_status: object = None
        self._lose = 0
        self._delayed: list[Event] | None = None
        self._faults: dict[str, deque[tuple[int | str | None, bool]]] = {}

    def is_async(self, thread: str) -> bool:
        return self.async_tools == "enabled" and thread != GRADER

    def now(self) -> float:
        return anyio.current_time() - self._start

    def record_must_stop(self, must_stop: bool) -> None:
        self.must_stop_at = min(self.must_stop_at, self.now() if must_stop else math.inf)

    def start_turn(self, thread: str = PRIMARY) -> None:
        t = self.threads[thread]
        require(t.status in ("new", "turn_ended", "retries_exhausted") and not t.batch and self._can_act(thread))
        require(thread == PRIMARY or self.threads[PRIMARY].status == "running")
        require(thread == PRIMARY or not self.threads[PRIMARY].batch or self.is_async(thread))
        if thread == CHILD and t.status == "new":
            self._append(self._event("session.thread_created", session_thread_id=thread, agent_name="child"))
        self._set_status(thread, "running")
        if thread == PRIMARY:
            self.send_message()
            self._move_to_log(*(row for row in self.pending if row["type"] == "user.message"))

    def emit_calls(self, *calls: Call) -> None:
        thread = calls[0].thread
        t = self.threads[thread]
        require(t.status == "running" and (not t.batch or self.is_async(thread)) and self._can_act(thread))
        require(thread != GRADER or not any(call.custom for call in calls))
        events: list[Event] = []
        for call in calls:
            shown = call.permission if self.custom_permissions or not call.custom else None
            self.calls[call.id] = CallState(call, shown)
            t.batch.append(call.id)
            input = {"id": call.id, "seconds": call.seconds, "output": call.output}
            event = self._event(
                "agent.custom_tool_use" if call.custom else "agent.tool_use", name=call.name, input=input
            )
            event.update(call.extra or {}, id=call.id)
            if shown:
                event["evaluated_permission"] = shown
            if thread != PRIMARY:
                event["session_thread_id"] = thread
            if thread == PRIMARY or call.id in self._blocked_on(thread):
                events.append(event)
        self._append(*events)

    def require_action(self, thread: str = PRIMARY, *other_ids: str) -> None:
        """`other_ids` are ids of no tool call."""
        t = self.threads[thread]
        require(
            t.status in ("running", "rescheduled", "retries_exhausted")
            and self._idles_on_calls(thread)
            and self._can_act(thread)
        )
        require(not self.is_async(thread) or self._blocked_on(thread) == t.batch)
        self._set_status(thread, "requires_action", *other_ids)

    def resume(self, thread: str = PRIMARY) -> None:
        """The thread runs again, even though it may still need results from clients."""
        t = self.threads[thread]
        has_work = self.is_async(thread) or len(self._blocked_on(thread)) < len(t.batch)
        require(((t.status == "requires_action" and has_work) or t.status == "rescheduled") and self._can_act(thread))
        self._set_status(thread, "running")

    def write_server_result(self, thread: str = PRIMARY) -> None:
        ids = [id for id in self.threads[thread].batch if id not in self._blocked_on(thread)]
        require(ids and self.threads[thread].status == "running" and self._can_act(thread))
        require(not (self.self_hosted and self._blocked_on(thread)))
        self._write_result(ids[0]) if thread == PRIMARY else self._resolve(ids[0])

    def process_input(self, thread: str = PRIMARY) -> None:
        """The thread takes one pending input, which moves to the log under the same id."""
        t = self.threads[thread]
        blocked_on = self._blocked_on(thread)
        require(
            blocked_on and t.status in ("running", "requires_action", "retries_exhausted") and self._can_act(thread)
        )
        if self.is_async(thread):
            return self._process_input_of_any_call(thread)
        head = self.calls[blocked_on[0]]
        confirming = head.call.permission not in ("allow", "deny") and not head.confirmed
        rows = [
            row for row in self.pending if target(row) in blocked_on and (row["type"] == CONFIRMATION) == confirming
        ]
        rows = [
            row for row in rows if target(row) == blocked_on[0] or self.calls[target(row)].call.permission == "allow"
        ]
        require(rows)
        self._take(rows[0])
        if t.status != "running" and (t.status == "retries_exhausted" or self._blocked_on(thread) != blocked_on):
            self._set_status(
                thread, "requires_action" if self._idles_on_calls(thread) and not head.call.by_server else "running"
            )

    def _process_input_of_any_call(self, thread: str) -> None:
        states = [self.calls[id] for id in self._blocked_on(thread)]
        confirming = {state.call.id: state.call.permission != "allow" and not state.confirmed for state in states}
        rows = [row for row in self.pending if confirming.get(target(row)) == (row["type"] == CONFIRMATION)]
        require(rows)
        if self.threads[thread].status != "running":
            self._set_status(thread, "running")
        self._take(rows[0])

    def _take(self, row: Event) -> None:
        self._move_to_log(row)
        if row["type"] != CONFIRMATION:
            self._resolve(target(row))
        elif row["result"] == "allow":
            self.calls[target(row)].confirmed = True
        else:
            self._write_result(target(row))

    def close_call(self, id: str, custom_result_type: str) -> None:
        """The script that made the call ends, or the server withdraws the call, while its thread keeps running."""
        require(id in self.calls)
        thread = self.calls[id].call.thread
        require(self.is_async(thread) and id in self.threads[thread].batch)
        require(self.threads[thread].status == "running" and self._can_act(thread))
        self._write_result(id, custom_result_type)

    def reschedule(self, thread: str = PRIMARY) -> None:
        require(
            self.threads[thread].status in ("running", "requires_action") and thread != GRADER and self._can_act(thread)
        )
        self._set_status(thread, "rescheduled")

    def exhaust_retries(self, thread: str = PRIMARY) -> None:
        """The thread still accepts the results of its calls."""
        t = self.threads[thread]
        require(
            t.status in ("running", "requires_action", "rescheduled") and thread != GRADER and self._can_act(thread)
        )
        self._set_status(thread, "retries_exhausted")

    def continue_without_results(self, thread: str = PRIMARY) -> None:
        """The log shows no results for the calls of the thread."""
        t = self.threads[thread]
        require(t.batch and t.status in ("running", "requires_action") and self._can_act(thread))
        require(not self.is_async(thread))
        t.batch.clear()
        self._set_status(thread, "running")

    def end_turn(self, thread: str = PRIMARY, stop_reason: str = "end_turn") -> None:
        t = self.threads[thread]
        require(t.status == "running" and not t.batch and self._can_act(thread))
        t.stop_reason = stop_reason
        self._set_status(thread, "turn_ended")

    def emit_early_end_turn(self) -> None:
        """The session's status says that the turn ended, though the subagent is running or requires action."""
        require(
            self.threads[PRIMARY].status == "turn_ended"
            and self.threads[CHILD].status in ("running", "requires_action")
        )
        require(self.state == "live")
        self._session_status = None
        self._append(self._status_event("session.status_", "end_turn", "idle", []))

    def update_session_status(self) -> None:
        require(self.state == "live" and self.threads[PRIMARY].status != "new")
        self._append(*self._session_events(PRIMARY))

    def emit_other_event(self, type: str) -> None:
        require(self.state == "live")
        self._append(self._event(type))

    def set_retrieved_status(self, status: str | None) -> None:
        self.retrieved_status = status

    def send_message(self) -> None:
        """The message is listed as pending until a turn starts, which may never happen."""
        require(self.state == "live")
        self._accept(PRIMARY, {"type": "user.message", "content": [{"type": "text", "text": "hi"}]})

    def confirm(self, id: str, result: str) -> None:
        require(self.state == "live" and id in self.calls)
        state = self.calls[id]
        require(state.shown_permission not in (None, "allow", "deny") and self._logged(id))
        event = {"type": CONFIRMATION, "tool_use_id": id, "result": result}
        state.confirmations.append(self._accept(state.call.thread, event))
        state.resolved |= state.confirmations[0]["result"] != "allow"

    def send_result(self, id: str) -> None:
        require(id in self.calls and self._logged(id))
        custom = "custom_" if self.calls[id].call.custom else ""
        event: Event = {"type": f"user.{custom}tool_result", f"{custom}tool_use_id": id, "content": []}
        require(self._send(event).json().get("data"))

    def interrupt(self, named: str | None = None) -> None:
        """The log shows no interrupt that names a subagent."""
        require(self.state == "live" and self.threads[PRIMARY].status != "new")
        interrupted = {None: (GRADER, CHILD, PRIMARY), PRIMARY: (GRADER, PRIMARY), CHILD: (CHILD,)}[named]
        stale = self._blocked_on(CHILD) if named is None and self.threads[CHILD].status == "requires_action" else []
        custom_result_type = "user.custom_tool_result" if self.async_tools == "enabled" else "agent.tool_result"
        for thread in interrupted:
            t = self.threads[thread]
            confirmations = [row for row in self.pending if target(row) in t.batch and row["type"] == CONFIRMATION]
            for id in list(t.batch):
                results = [row for row in self.pending if target(row) == id and row["type"] != CONFIRMATION]
                self._move_to_log(*results[:1])
                self._resolve(id) if results else self._write_result(id, custom_result_type)
            self._move_to_log(*confirmations)
        if named != CHILD:
            self._move_to_log(*(row for row in self.pending if row["type"] == "user.message"))
            self._append(self._event("user.interrupt"))
        for thread in interrupted:
            if self.threads[thread].status not in ("new", "turn_ended", "terminated"):
                self.threads[thread].stop_reason = "end_turn"
                self._set_status(thread, "turn_ended", session_too=False)
        if stale:
            # The session's status lags the subagent's.
            self._append(self._status_event("session.status_", "requires_action", "idle", stale))
            self._session_status = None
        self._append(*self._session_events(named or PRIMARY))

    def terminate_thread(self, visible: bool = True) -> None:
        """The subagent's thread is archived or fails. No result is written, and the log may not show it."""
        t = self.threads[CHILD]
        require(self.state == "live" and t.status not in ("new", "terminated"))
        t.batch.clear()
        self._set_status(CHILD, "terminated", visible=visible)

    def resume_terminated_thread(self) -> None:
        require(self.state == "live" and self.threads[CHILD].status == "terminated")
        self._set_status(CHILD, "running")

    def terminate(self) -> None:
        require(self.state == "live")
        self._set_status(PRIMARY, "terminated", session_too=False)
        self._append(self._event("session.status_terminated"))
        self._end("terminated")

    def archive(self, published: bool = True) -> None:
        """Only streams that are open now can show it. They may not, and then they stay open."""
        require(self.state == "live" and self.status() == "idle")
        self._end("terminated", self._event("session.status_terminated") if published else None)

    def delete(self, published: bool = True) -> None:
        require(self.state != "deleted" and self.status() in ("idle", "terminated"))
        self._end("deleted", self._event("session.deleted") if published else None)

    def lose(self, appends: int = 1) -> None:
        self._lose += appends

    def duplicate(self, appends: int = 1) -> None:
        for stream in self.streams:
            sent = {*stream.delivered, *(item["id"] for item in stream.queue if isinstance(item, dict))}
            stream.push(*(event for append in self._appends[-appends:] for event in append if event["id"] in sent))

    def reorder(self) -> None:
        """Streams get the next append after the one that follows it, unless that would put a result before its call."""
        self._delayed = self._delayed or []

    def deliver_in_one_chunk(self) -> None:
        """The runner reads all the events that are waiting on a stream at once, and its first read does not wait."""
        self.in_one_chunk = True

    def close_stream(self, how: str = "eof") -> None:
        """`how` is `eof`, `error` (an error frame), `reset` or `bug` (an exception that no API failure raises)."""
        for stream in self.streams:
            stream.push(how)

    def fail(self, kind: str, status: int | str | None, times: int = 1, committed: bool = False) -> None:
        """The next requests of `kind` get `status`, a connection error for `reset`, or no response for `hang`.

        `html` and `half_json` are a 200 with a body that is not from the API. `None` does not fail one.
        """
        self._faults.setdefault(kind, deque()).extend([(status, committed)] * times)

    def status(self) -> str:
        statuses = {thread.status for thread in self.threads.values()}
        if self.state != "live":
            return "terminated"
        if self.retrieved_status:
            return self.retrieved_status
        return "running" if "running" in statuses else "rescheduling" if "rescheduled" in statuses else "idle"

    async def handle(self, request: httpx2.Request) -> httpx2.Response:
        path = request.url.path.removeprefix("/v1/sessions/sesn_1")
        kind = {"": "get", "/events/stream": "stream", "/events": "list" if request.method == "GET" else "send"}[path]
        at = self.now()
        await anyio.sleep(self.latency / 2)

        faults = self._faults.get(kind)
        fault, committed = faults.popleft() if faults else (None, False)
        response = self._respond(kind, request) if fault is None or committed else None
        status = fault or (response.status_code if response else 0)
        self.trace.requests.append(Request(at, kind, status, request))
        if kind == "send":
            self.trace.posts.append(Post(at, json.loads(request.content)["events"], status))
        try:
            await anyio.sleep(
                request.extensions["timeout"]["read"] if fault == "hang" else self.latency / 2 + MIN_LATENCY
            )
        except BaseException:
            if response is not None and isinstance(response.stream, Connection):
                self.streams.remove(response.stream)
            raise

        self.record_must_stop(kind != "send" and is_fatal(status))
        if fault == "reset":
            raise httpx2.ConnectError("connection reset")
        if fault == "hang":
            raise httpx2.ReadTimeout("timed out")
        if fault == "html":
            return httpx2.Response(200, html="<html>")
        if fault == "half_json":
            return httpx2.Response(200, content=b'{"data": [', headers={"content-type": "application/json"})
        if response is None or fault is not None:
            return error(int(status), "injected")
        if kind == "list" and status == 200 and self._newest is not None:
            for event in response.json()["data"]:
                self._newest.paged_at[event["id"]] = self.now()
        if kind == "list" and status == 200 and response.json()["next_page"] is None:
            self.view = self._newest
            assert self.view is not None
            types = {event["type"] for event in self.view.listed}
            self.record_must_stop(self.view.session_status == "terminated" or "session.status_terminated" in types)
            self.view.listed_at = self.now()
            self.active_at = self.active_at if self.view.session_status == "idle" else self.now()
            for event in self.view.listed:
                self.view.delivered.add(event["id"])
                self.first_seen.setdefault(event["id"], self.view.paged_at[event["id"]])
        return response

    def _respond(self, kind: str, request: httpx2.Request) -> httpx2.Response:
        if self.state == "deleted":
            return error(404, "Session not found")
        if kind == "stream":
            assert not self.streams, "the runner opened a second event stream"
            self._newest = Connection(self)
            self.streams.append(self._newest)
            return httpx2.Response(200, stream=self._newest, headers={"content-type": "text/event-stream"})
        assert self._newest is not None, "the session was used before a stream was opened"
        if kind == "get":
            self._newest.session_status, self._newest.retrieved_at = self.status(), self.now() - self.latency / 2
            async_tools = {"async_tools": {"type": self.async_tools}} if self.async_tools else {}
            return httpx2.Response(
                200, json={"id": "sesn_1", "type": "session", "status": self.status(), **async_tools}
            )
        if kind == "list":
            types = request.url.params.get_list("types[]")
            log = [event for event in self.log if not types or event["type"] in types]
            pending = [row for row in self.pending if not types or row["type"] in types]
            start = int(request.url.params.get("page", 0))
            end = start + min(int(request.url.params.get("limit", 20)), self.page_size)
            last = end >= len(log)
            page = [*log[start:end], *(pending if last and self.lists_pending else [])]
            self._newest.filtered_out = {event["id"] for event in self.log} - {event["id"] for event in log}
            self._newest.listed = [*(self._newest.listed if start else []), *page]
            return httpx2.Response(200, json={"data": page, "next_page": None if last else str(end)})
        if len(request.content) > MAX_BODY:
            return error(413, "Request is too large")
        return self._send(json.loads(request.content)["events"][0])

    def _send(self, event: Event) -> httpx2.Response:
        state = self.calls.get(target(event))
        content = event.get("content", [])
        if self.state != "live":
            return error(400, "Cannot send events to archived session")
        if any(block.get("text") == "" or (event.get("is_error") and block["type"] != "text") for block in content):
            return error(400, "Invalid content")
        if (
            state is None
            or state.call.by_server
            or state.call.custom != (event["type"] == "user.custom_tool_result")
            or self.threads[state.call.thread].status == "terminated"
        ):
            return error(400, "The id does not match any tool use event")
        if state.resolved:
            return httpx2.Response(200, json={"data": []})
        if state.call.permission != "allow" and not state.confirmations:
            return error(400, "The tool use is not allowed")
        state.resolved = True
        row = self._accept(state.call.thread, event)
        state.results.add(row["id"])
        return httpx2.Response(200, json={"data": [row]})

    def _event(self, type: str, **fields: Any) -> Event:
        return {"id": f"sevt_{next(self._ids)}", "type": type, "processed_at": PROCESSED_AT, **fields}

    def _logged(self, id: str) -> bool:
        return any(event["id"] == id for event in self.log)

    def _can_act(self, thread: str) -> bool:
        grading = self.threads[GRADER].status in ("running", "requires_action")
        return self.state == "live" and not (thread == PRIMARY and grading)

    def _blocked_on(self, thread: str) -> list[str]:
        states = [self.calls[id] for id in self.threads[thread].batch]
        return [
            state.call.id
            for state in states
            if state.call.permission != "deny"
            and (not state.call.by_server or (state.call.permission != "allow" and not state.confirmed))
        ]

    def _idles_on_calls(self, thread: str) -> bool:
        return any(
            not self.self_hosted or state.call.custom or (state.call.permission != "allow" and not state.confirmed)
            for state in (self.calls[id] for id in self._blocked_on(thread))
        )

    def _accept(self, thread: str, event: Event) -> Event:
        row = self._event(**event, **({} if thread == PRIMARY else {"session_thread_id": thread}))
        del row["processed_at"]
        self.pending.append(row)
        return row

    def _move_to_log(self, *rows: Event) -> None:
        self.pending = [row for row in self.pending if row not in rows]
        self._append(*({**row, "processed_at": PROCESSED_AT} for row in rows))

    def _resolve(self, id: str) -> None:
        self.calls[id].resolved = True
        self.threads[self.calls[id].call.thread].batch.remove(id)
        self.pending = [row for row in self.pending if target(row) != id]

    def _write_result(self, id: str, custom_result_type: str = "user.custom_tool_result") -> None:
        """The log shows the result that closes a subagent's call only with async tools."""
        state = self.calls[id]
        thread = state.call.thread
        self._resolve(id)
        if thread == PRIMARY or (self.is_async(thread) and self._logged(id)):
            as_user = state.call.custom and custom_result_type == "user.custom_tool_result"
            kind = "custom_" if as_user else "mcp_" if state.call.extra == MCP else ""
            event = self._event(f"{'user' if as_user else 'agent'}.{kind}tool_result", **{f"{kind}tool_use_id": id})
            if thread != PRIMARY:
                event["session_thread_id"] = thread
            state.results.add(event["id"])
            self._append(event)

    def _set_status(
        self, thread: str, status: str, *other_ids: str, visible: bool = True, session_too: bool = True
    ) -> None:
        t = self.threads[thread]
        t.status = status
        events: list[Event] = []
        if thread == GRADER and status == "turn_ended":
            events.append(self._event("span.outcome_evaluation_end"))
        if visible and thread != GRADER and (status != "rescheduled" or thread == PRIMARY):
            reasons = {reason: reason for reason in ("requires_action", "retries_exhausted")}
            reasons["turn_ended"] = t.stop_reason
            ids = [*self._blocked_on(thread), *other_ids]
            events.append(self._status_event("session.thread_status_", reasons.get(status), status, ids))
            events[-1].update(session_thread_id=thread, agent_name="agent")
        session = self._session_events(thread, *other_ids) if session_too else []
        self._append(*([*session, *events] if status == "running" else [*events, *session]))

    def _session_events(self, thread: str, *other_ids: str) -> list[Event]:
        """The session's status comes from the statuses of all threads, or only the primary thread's if that failed."""
        blocked_on = [
            id
            for name, other in self.threads.items()
            if other.status == "requires_action"
            for id in self._blocked_on(name)
        ]
        primary = self.threads[PRIMARY]
        session: tuple[str | None, str, list[str]]
        if primary.status == "retries_exhausted":
            session = ("retries_exhausted", "idle", [])
        elif self.status() != "idle":
            session = (None, "rescheduled" if primary.status == "rescheduled" else "running", [])
        elif blocked_on:
            session = ("requires_action", "idle", [*blocked_on, *other_ids])
        else:
            session = (primary.stop_reason, "idle", [])
        if session == self._session_status or (session[0] is None and thread != PRIMARY):
            return []
        self._session_status = session
        return [self._event("session.usage")] * bool(session[0]) + [self._status_event("session.status_", *session)]

    def _status_event(self, prefix: str, stop_reason: str | None, status: str, ids: list[str]) -> Event:
        if stop_reason is None:
            return self._event(prefix + status)
        # The API does not promise that the ids are in the order of the calls.
        event_ids = {"event_ids": ids[::-1]} if stop_reason == "requires_action" else {}
        return self._event(prefix + "idle", stop_reason={"type": stop_reason, **event_ids})

    def _append(self, *events: Event) -> None:
        if not events:
            return
        self.log.extend(events)
        for event in events:
            self._record_waits(event)
        if self._lose:
            self._lose -= 1
        elif self._delayed == []:
            self._delayed = list(events)
        else:
            self._appends.append(list(events))
            delayed, self._delayed = self._delayed or [], None
            answered = {target(event) for event in events if event["type"].endswith("tool_result")}
            in_order = not delayed or any(event["id"] in answered for event in delayed)
            for stream in self.streams:
                stream.in_order &= in_order
                stream.push(*((*delayed, *events) if in_order else (*events, *delayed)))

    def _record_waits(self, event: Event) -> None:
        stop_reason = event.get("stop_reason", {})
        ends_wait = stop_reason.get("type") not in ("requires_action", "retries_exhausted")
        for id, state in self.calls.items():
            if id in stop_reason.get("event_ids", []):
                state.listed_by.add(event["id"])
            elif (event["type"] == "session.status_idle" and ends_wait) or (
                event["type"] in ("session.thread_status_idle", "session.thread_status_terminated")
                and event["session_thread_id"] == state.call.thread != PRIMARY
            ):
                state.wait_ended_by.add(event["id"])

    def _end(self, state: str, *published: Event | None) -> None:
        self.state = state
        for stream in self.streams:
            if None not in published:
                stream.push(*filter(None, published), "eof")


CONFIRMATION = "user.tool_confirmation"
PROCESSED_AT = "2026-01-01T00:00:00Z"


def target(event: Event) -> str:
    return event.get("tool_use_id") or event.get("custom_tool_use_id") or event.get("mcp_tool_use_id") or ""


def is_fatal(status: int | str) -> bool:
    return isinstance(status, int) and 400 <= status < 500 and status not in (408, 409, 429)


def error(status: int, message: str) -> httpx2.Response:
    return httpx2.Response(status, json={"type": "error", "error": {"type": "error", "message": message}})


class Tool(BetaAsyncBuiltinFunctionTool):
    def __init__(self, name: str, fn: Callable[[Any], Awaitable[Any]], close: Callable[[], Any] | None = None) -> None:
        self._name, self._fn, self.close = name, fn, close

    @override
    def to_dict(self) -> BetaToolParam:
        return {"name": self._name, "input_schema": {"type": "object"}}

    @override
    async def call(self, input: object) -> Any:
        return await self._fn(input)


class SyncTool(BetaBuiltinFunctionTool):
    def __init__(self, name: str, fn: Callable[[object], BetaFunctionToolResultType]) -> None:
        self._name, self._fn, self.started = name, fn, threading.Event()

    @override
    def to_dict(self) -> BetaToolParam:
        return {"name": self._name, "input_schema": {"type": "object"}}

    @override
    def call(self, input: object) -> BetaFunctionToolResultType:
        self.started.set()
        return self._fn(input)


OWNED = ("bash", "lookup", "read", "write", "edit")


def default_tools(session: FakeSession, observer: Observer) -> list[Tool]:
    async def call(input: dict[str, Any]) -> str:
        observer.tool_started(session, input["id"])
        session.trace.starts.append((session.now(), input["id"]))
        how = "cancelled"
        try:
            await anyio.sleep(input["seconds"] + TOOL_OVERHEAD)
            how = "finished"
        finally:
            session.trace.tool_ends[input["id"]] = (session.now(), how)
            observer.tool_ended(session, input["id"])
        if input["output"] == "raise":
            raise RuntimeError("failed")
        if input["output"] == "error_image":
            raise ToolError([IMAGE])  # pyright: ignore[reportArgumentType]
        return "x" * MAX_BODY if input["output"] == "huge" else f"ran {input['id']}"

    return [Tool(name, call) for name in OWNED]


def returning(value: object) -> Callable[[Any], Awaitable[Any]]:
    async def fn(_input: object) -> object:
        return value

    return fn


def raising(error: Exception) -> Callable[[Any], Awaitable[Any]]:
    async def fn(_input: object) -> object:
        raise error

    return fn


def once_cancelled(outcome: Callable[[Any], Awaitable[Any]]) -> Callable[[Any], Awaitable[Any]]:
    async def fn(input: object) -> object:
        try:
            await anyio.sleep_forever()
        except anyio.get_cancelled_exc_class():
            return await outcome(input)

    return fn


def cases(names: str, **rows: Any) -> pytest.MarkDecorator:
    return pytest.mark.parametrize(names, rows.values(), ids=list(rows))


def timed(at: float, actions: Iterable[Step]) -> list[Step]:
    return [(at, *action) for action in actions]


def wait_until(condition: Callable[[Trace], object]) -> Step:
    return ("wait_until", condition)


def once_started(tool: SyncTool) -> Step:
    return (0.1, *wait_until(lambda _: tool.started.is_set()))


def running(thread: str, at: float = 0) -> list[Step]:
    return [(at, "start_turn")] + [(at, "start_turn", thread)] * (thread != PRIMARY)


def requiring_action(*calls: Call, at: float = 0) -> list[Step]:
    thread = calls[0].thread
    return [*running(thread, at), (at, "emit_calls", *calls), (at, "require_action", thread)]


class Observer:
    def tool_started(self, session: FakeSession, id: str) -> None: ...
    def tool_ended(self, session: FakeSession, id: str) -> None: ...
    def yielded(self, session: FakeSession, call: DispatchedToolCall) -> None: ...
    def stream_closed(self, session: FakeSession, stream: Connection) -> None: ...
    def before_step(self, session: FakeSession) -> None: ...
    def finished(self, session: FakeSession) -> None: ...


def run(
    steps: Sequence[Step],
    *,
    until: float = 1000,
    tools: Sequence[Any] | None = None,
    consumer_seconds: float = 0,
    consumer: Callable[[Any], Awaitable[object]] | None = None,
    jitter: float = 1,
    skip_disabled: bool = False,
    observer: Observer | None = None,
    backend: str = "virtual",
    runner: Callable[..., Any] = SessionToolRunner,
    client_options: dict[str, Any] | None = None,
    latency: float = 0,
    page_size: int = 1000,
    custom_permissions: bool = True,
    lists_pending: bool = True,
    self_hosted: bool = False,
    async_tools: str | None = None,
    **runner_options: Any,
) -> Trace:
    """A step's action may be `cancel_consumer`, or a function of the session that returns candidate actions, and the
    first one that the API can take is applied. `jitter` is where `random.uniform` lands between its bounds.
    """
    watch = observer or Observer()

    async def main() -> Trace:
        session = FakeSession(
            latency=latency,
            page_size=page_size,
            custom_permissions=custom_permissions,
            lists_pending=lists_pending,
            self_hosted=self_hosted,
            async_tools=async_tools,
        )
        session.on_close = lambda stream: watch.stream_closed(session, stream)
        trace = session.trace
        consuming = anyio.CancelScope()

        def cancel_consumer() -> None:
            trace.cancelled = session.now() if trace.cancelled is None else trace.cancelled
            consuming.cancel()

        def apply(at: float, *step: Any) -> None:
            candidates: Iterable[Step] = [step] if isinstance(step[0], str) else step[0](session)
            for action, *args in candidates:
                with contextlib.suppress(Disabled) if skip_disabled else contextlib.nullcontext():
                    cancel_consumer() if action == "cancel_consumer" else getattr(session, action)(*args)
                    trace.steps.append((at, action, *args))
                    return

        async def apply_on_time() -> None:
            all_steps: list[Step] = [*steps, (until, "cancel_consumer")]
            for step in sorted(all_steps, key=lambda step: step[0]):
                if step[1] == "wait_until":
                    while not step[2](trace) and session.now() < until:
                        await anyio.sleep(0.01)
                elif step[0] > 0:
                    await anyio.sleep(max(0, step[0] - session.now()))
                    watch.before_step(session)
                    apply(*step)

        async def record(calls: Any) -> None:
            async for call in calls:
                watch.yielded(session, call)
                trace.yields.append((session.now(), call))
                await anyio.sleep(consumer_seconds)

        for step in steps:
            if step[0] == 0:
                apply(*step)
        http_client = httpx2.AsyncClient(transport=httpx2.MockTransport(session.handle))
        options: dict[str, Any] = {"api_key": "api_key", "max_retries": 0, **(client_options or {})}
        async with AsyncAnthropic(base_url="http://api.test", http_client=http_client, **options) as client:
            used = default_tools(session, watch) if tools is None else tools
            async with anyio.create_task_group() as tg:
                tg.start_soon(apply_on_time)
                with consuming:
                    built = runner(client, "sesn_1", tools=used, **runner_options)
                    scope = contextlib.nullcontext(built) if consumer else contextlib.aclosing(aiter(built))
                    try:
                        async with scope as calls:
                            await (consumer or record)(calls)
                    except APIStatusError as e:
                        trace.error = e
                    trace.ended = session.now()
                trace.exited = session.now()
                watch.finished(session)
                tg.cancel_scope.cancel()
        assert not session.streams, "the runner left an event stream open"
        return trace

    def uniform(low: float, high: float) -> float:
        return low + (high - low) * jitter

    with mock.patch("random.uniform", uniform):
        if backend == "virtual":
            return anyio.run(main, backend_options={"loop_factory": VirtualClockLoop})
        return anyio.run(main, backend=backend)


class VirtualClockLoop(asyncio.SelectorEventLoop):
    RESOLUTION = 2.0**-30
    """A power of two, so that sums of clock readings and delays are exact."""

    def __init__(self) -> None:
        self._ticks = 0
        super().__init__(JumpingSelector(self))

    @override
    def time(self) -> float:
        return self._ticks * self.RESOLUTION

    def advance(self, seconds: float) -> None:
        self._ticks = math.ceil((self.time() + seconds) / self.RESOLUTION)

    @override
    def run_in_executor(self, executor: Any, func: Callable[..., Any], *args: Any) -> asyncio.Future[Any]:
        # The client's first request uses a thread, and the clock must not jump while it works.
        future = self.create_future()
        future.set_result(func(*args))
        return future


class JumpingSelector(selectors.DefaultSelector):
    def __init__(self, loop: VirtualClockLoop) -> None:
        super().__init__()
        self._loop = loop

    @override
    def select(self, timeout: float | None = None) -> list[tuple[selectors.SelectorKey, int]]:
        ready = super().select(0)
        if ready or timeout is None:
            return ready or super().select(None)
        self._loop.advance(timeout)
        return []
