from __future__ import annotations

import math
import logging
import itertools
from random import Random
from typing import Any, cast
from functools import partial
from contextlib import AsyncExitStack, suppress
from dataclasses import replace
from collections.abc import Iterator, Sequence, AsyncIterator
from typing_extensions import override

import anyio
import pytest
from hypothesis import Phase, HealthCheck, note, given, settings, strategies as st

from anthropic import APIStatusError, AsyncAnthropic
from anthropic.lib.environments import SessionToolRunner, DispatchedToolCall

from ._fake_sessions_api import (
    MCP,
    CHILD,
    OWNED,
    GRADER,
    PRIMARY,
    MIN_LATENCY,
    Call,
    Post,
    Step,
    Tool,
    Trace,
    Observer,
    CallState,
    Connection,
    FakeSession,
    run,
    cases,
    target,
    running,
    is_fatal,
    requiring_action,
)

RECOVERY_TIME = 6500.0
"""How long the final checks wait after the last step for inactive streams to close, faults to end and calls to finish.

It is a margin well above what generated schedules tend to need, not a bound: enough slow calls and failed posts take
longer.
"""

quick = settings(
    deadline=None,
    report_multiple_bugs=False,
    phases=[phase for phase in Phase if phase != Phase.explain],
    suppress_health_check=[HealthCheck.too_slow],
)


@pytest.fixture(autouse=True, scope="module")
def without_logs() -> Iterator[None]:
    logging.disable()
    yield
    logging.disable(logging.NOTSET)


toolset_calls = st.builds(
    Call,
    id=st.just(""),
    name=st.sampled_from([*["bash"] * 3, "read", "write", "edit"]),
    permission=st.sampled_from([*["allow"] * 6, "ask", "deny", "a_future_permission"]),
    seconds=st.sampled_from([3, 0, 1, 10, 30, 200, 400]),
    output=st.sampled_from(["ok", "ok", "raise", "error_image", "huge"]),
)
others = st.sampled_from(
    [
        *[Call("", "lookup", custom=True, seconds=1)] * 4,
        Call("", "other_clients_tool", custom=True),
        Call("", "other_clients_tool", permission="ask"),
        # The agent has no tool of this name, so the server refuses the call.
        Call("", "no_such_tool", custom=True, permission="deny"),
        Call("", "lookup", custom=True, permission="deny"),
        Call("", "web_fetch", by_server=True),
        Call("", "web_search", by_server=True, permission="ask"),
        Call("", "lookup", by_server=True, permission="ask", extra=MCP),
    ]
)

THREADS = (PRIMARY, PRIMARY, CHILD, CHILD, GRADER)
# A schedule fills in the calls of `emit_calls` and the call that `confirm`, `send_result` and `close_call` apply to.
PROGRESS: list[Step] = [
    *itertools.product(["emit_calls", "require_action", "process_input"] * 3, THREADS),
    *itertools.product(["start_turn", "resume", "write_server_result", "end_turn"], THREADS),
    *[("start_turn", CHILD)] * 4,
    *itertools.product(["confirm"], ["allow", "allow", "deny", "a_future_result"]),
    ("send_result",),
    *itertools.product(["close_call"], ["user.custom_tool_result", "agent.tool_result"]),
]
UNUSUAL_ACTIONS: list[Step] = [
    *itertools.product(["interrupt"], [None, CHILD, PRIMARY]),
    *itertools.product(["reschedule", "exhaust_retries", "exhaust_retries"] * 2, [PRIMARY, CHILD]),
    *itertools.product(["end_turn"], [PRIMARY], ["refusal", "budget_reached", "a_future_stop_reason"] * 3),
    *itertools.product(["terminate_thread"], [True, False]),
    *[("resume_terminated_thread",)] * 4,
    *[("continue_without_results",), ("continue_without_results", CHILD)] * 3,
    *[("emit_early_end_turn",)] * 20,
    ("require_action", PRIMARY, "sevt_not_a_call"),
    ("update_session_status",),
    ("send_message",),
    *itertools.product(["set_retrieved_status"], [None, None, "a_future_status"]),
    *itertools.product(["emit_other_event"], ["session.updated", "user.interrupt", "session.status_of_the_future"]),
]
PUBLISHED_ENDINGS: list[Step] = [("terminate",), ("archive",), ("delete",)]
ENDINGS: list[Step] = [*PUBLISHED_ENDINGS, ("archive", False), ("delete", False)]
RECONNECTS: list[Step] = [
    *itertools.product(["close_stream"], ["eof", "error", "reset"]),
    *itertools.product(["duplicate"], [1, 3, 6]),
]
FAULTS: list[Step] = [
    *RECONNECTS,
    *itertools.product(["lose"], [1, 2]),
    ("reorder",),
    *itertools.product(["fail"], ["stream", "list", "get", "send"], [503, "reset"], [2]),
    *itertools.product(["fail"], ["list", "get"], ["html", "half_json"]),
    *itertools.product(["fail"], ["send"], [503, "reset"], [1], [True]),
    *itertools.product(["fail"], ["stream", "send", "send"], [503], [6]),
    *itertools.product(["fail"], ["send"], ["hang"], [1, 3]),
    # Enough to reach the end of the retry window.
    ("fail", "send", 503, 15),
]
RARE: list[Step] = [
    *ENDINGS,
    ("cancel_consumer",),
    *itertools.product(["fail"], ["stream", "list", "get", "send"], [403]),
]
WITH_SUBAGENT: list[Step] = [("start_turn",), ("start_turn", CHILD)]
FIRST_STEPS: list[list[Step]] = [
    [],
    WITH_SUBAGENT,
    [*WITH_SUBAGENT, ("exhaust_retries",)],
    [*WITH_SUBAGENT, ("end_turn",), ("emit_early_end_turn",)],
]


def schedule(data: st.DataObject, kinds: list[list[Step]], gaps: list[float]) -> list[Step]:
    calls = [data.draw(kind) for kind in [*[toolset_calls] * 6, *[others] * 6]]
    # Without some of the actions, a schedule stays longer in states that they would end.
    actions = list(dict.fromkeys(itertools.chain(*kinds)))
    left_out = Random(data.draw(st.integers(0, 999))).sample(actions, len(actions) // 3)

    def candidates(session: FakeSession) -> Iterator[Step]:
        random = Random(f"{data.draw(st.integers(0, 999))} {len(session.trace.steps)}")
        kind = [step for step in random.choice(kinds) if step not in left_out]
        for name, *args in random.sample(kind, len(kind)):
            if name == "emit_calls":
                batch = range(len(session.calls), len(session.calls) + random.randint(1, 4))
                args = [replace(random.choice(calls), id=f"call_{n}", thread=args[0]) for n in batch]
            elif name in ("confirm", "send_result", "close_call"):
                args = [random.choice(["", *list(session.calls)[-4:]]), *args]
            yield name, *args

    in_history = [0.0] * data.draw(st.integers(0, 10))
    live = list(itertools.accumulate(data.draw(st.lists(st.sampled_from(gaps), min_size=20, max_size=40))))
    first_steps = [(0, *step) for step in data.draw(st.sampled_from(FIRST_STEPS))]
    return [*first_steps, *((at, candidates) for at in [*in_history, *live])]


class Oracle(Observer):
    def __init__(self, max_idle: float | None, until: float, max_calls: float = 1) -> None:
        self.max_idle, self.until, self.max_calls = max_idle, until, max_calls
        self.violations: list[str] = []
        self.closed: list[Connection] = []
        self.reads_after_countdown: list[Connection] = []

    def check(self, session: FakeSession, holds: object, violation: str) -> None:
        if not holds:
            self.violations.append(f"{session.now():.3f}s: {violation}")

    def was_given(self, session: FakeSession, ids: set[str]) -> bool:
        return session.view is not None and not ids.isdisjoint(session.view.delivered)

    def stopping_since(self, session: FakeSession) -> float:
        return min(session.must_stop_at, self.stopped_by_app_at(session))

    def stopped_by_app_at(self, session: FakeSession) -> float:
        cancelled = session.trace.cancelled
        return math.inf if cancelled is None else cancelled

    def up_to_date(self, session: FakeSession) -> bool:
        view = session.view
        if view is None or not view.in_order:
            return False
        return {event["id"] for event in session.log} <= view.delivered | view.filtered_out

    def permission(self, session: FakeSession, state: CallState) -> str:
        if state.shown_permission in (None, "allow", "deny"):
            return state.shown_permission or "allow"
        known = [row["result"] for row in state.confirmations if self.was_given(session, {row["id"]})]
        return "unconfirmed" if not known else "allow" if known[0] == "allow" else "deny"

    def unhandled(self, session: FakeSession) -> list[CallState]:
        handled = {*session.trace.started, *(call.tool_use_id for call in session.trace.calls)}
        return [
            state
            for id, state in session.calls.items()
            if id not in handled
            and state.call.extra != MCP
            and self.was_given(session, {id})
            and (self.waited_on(session, state) or self.denied(session, state))
        ]

    def waited_on(self, session: FakeSession, state: CallState) -> bool:
        return bool(
            (state.shown_permission or state.call.thread != PRIMARY or self.was_given(session, state.listed_by))
            and not self.was_given(session, state.results)
            and not self.wait_ended(session, state)
        )

    def denied(self, session: FakeSession, state: CallState) -> bool:
        if session.view is None or self.permission(session, state) != "deny":
            return False
        if not session.view.in_order:
            return True
        events = [event for event in [*session.log, *session.pending] if event["id"] in session.view.delivered]
        first_input = next((event for event in events if target(event) == state.call.id), None)
        before_result = (
            state.shown_permission == "deny" or first_input is None or first_input["id"] not in state.results
        )
        return before_result and not self.seems_terminated(session, state.call.thread)

    def seems_terminated(self, session: FakeSession, thread: str) -> bool:
        """Whether the thread's newest status is a termination, going by the events that the runner was given.

        Any of its statuses counts if the runner was given events out of order.
        """
        assert session.view is not None
        statuses = [
            event["type"]
            for event in session.log
            if event["id"] in session.view.delivered
            and event["type"].startswith("session.thread_status_")
            and event["session_thread_id"] == thread
        ]
        terminated = "session.thread_status_terminated"
        return statuses[-1:] == [terminated] if session.view.in_order else terminated in statuses

    def was_terminated(self, session: FakeSession, id: str) -> bool:
        thread = session.calls[id].call.thread
        return any(
            event["type"] == "session.thread_status_terminated" and event["session_thread_id"] == thread
            for event in session.log
        )

    def wait_ended(self, session: FakeSession, state: CallState) -> bool:
        if session.view is None or not session.view.in_order:
            return False
        ids = (state.listed_by | state.wait_ended_by) & session.view.delivered
        events = [event for event in session.log if event["id"] in ids]
        by_thread = [event for event in events if "session_thread_id" in event]
        return any(event["id"] in state.wait_ended_by for event in [*events[-1:], *by_thread[-1:]])

    def resolved(self, session: FakeSession, id: str) -> bool:
        assert session.view is not None
        state = session.calls[id]
        ids = (state.listed_by | state.wait_ended_by) & session.view.delivered
        newest = [event for event in session.log if event["id"] in ids and "session_thread_id" in event][-1:]
        return self.was_given(session, state.results) or any(
            event["id"] in state.wait_ended_by and event.get("stop_reason", {}).get("type") != "retries_exhausted"
            for event in newest
        )

    def runnable(self, session: FakeSession) -> list[str]:
        return [
            state.call.id
            for state in self.unhandled(session)
            if state.call.name in OWNED
            and self.permission(session, state) == "allow"
            and not self.behind_unanswered_call(session, state)
        ]

    def behind_unanswered_call(self, session: FakeSession, state: CallState) -> bool:
        if session.view is None or not session.view.in_order or session.is_async(state.call.thread):
            return False
        events = [event for event in session.log if event["id"] in session.view.delivered]
        positions = {event["id"]: n for n, event in enumerate(events)}
        threads = {event["session_thread_id"] for event in events if event["type"].startswith("session.thread_status_")}

        def listed_at(other: CallState) -> int:
            return max((positions.get(id, -1) for id in other.listed_by), default=-1)

        def unanswered(other: CallState) -> bool:
            if other.call.extra == MCP or other.call.name not in OWNED:
                return False
            if self.was_given(session, other.results) or self.wait_ended(session, other):
                return False
            if not self.waited_on(session, other):
                idles = [
                    event for event in events[positions[other.call.id] :] if event["type"] == "session.status_idle"
                ]
                return all(event["stop_reason"]["type"] == "requires_action" for event in idles)
            return self.permission(session, other) == "unconfirmed"

        return state.call.thread in {PRIMARY, *threads} and any(
            other.call.thread == state.call.thread
            and other.call.id in positions
            and listed_at(other) >= listed_at(state)
            and unanswered(other)
            for other in itertools.takewhile(lambda other: other is not state, session.calls.values())
        )

    def within_limits(self, session: FakeSession, running: set[str], id: str) -> bool:
        def concurrency_group(of: str) -> str:
            call = session.calls[of].call
            if not session.is_async(call.thread):
                return call.thread
            return of if call.custom else f"{call.thread} {'files' if call.name in ('write', 'edit') else call.name}"

        return len(running) < self.max_calls and concurrency_group(id) not in map(concurrency_group, running)

    def startable(self, session: FakeSession, running: set[str]) -> list[str]:
        """The calls of `running` start at the same instant, and so in any order."""
        starting: list[str] = []
        for id in self.runnable(session):
            if self.within_limits(session, {*running, *starting}, id):
                starting.append(id)
        return starting

    def unposted(self, session: FakeSession) -> set[str]:
        last = {target(post.events[0]): post.status for post in session.trace.posts}
        posted = {id for id, status in last.items() if status == 200 or is_fatal(status)}
        # The runner posts no result to a terminated thread, so a call of one is over as soon as its tool ends.
        never_posted = {
            id
            for id in session.trace.tool_ends
            if id not in last and self.seems_terminated(session, session.calls[id].call.thread)
        }
        return self.unyielded(session) - posted - never_posted

    def unyielded(self, session: FakeSession) -> set[str]:
        return set(session.trace.started) - {call.tool_use_id for call in session.trace.calls}

    def turn_ending_idle(self, events: list[dict[str, Any]]) -> str | None:
        statuses = [event for event in events if event["type"].startswith("session.status_")]
        reason = statuses[-1].get("stop_reason", {}).get("type") if statuses else None
        return statuses[-1]["id"] if reason not in (None, "requires_action") else None

    def countdown_end(self, session: FakeSession) -> float:
        assert session.view is not None
        events = [event for event in session.log if event["id"] in session.view.delivered]
        idle = self.turn_ending_idle(events)
        if idle is None or self.max_idle is None or self.unyielded(session):
            return math.inf
        later = itertools.dropwhile(lambda event: event["id"] != idle, events)
        stops = [session.first_seen[event["id"]] for event in later if event["type"].endswith(("_idle", "_terminated"))]
        finished = [at for at, call in session.trace.yields if call.result is not None]
        return max([*stops, *finished, session.active_at]) + self.max_idle

    def next_attempt(self, session: FakeSession, posts: list[Post]) -> float | None:
        failed = posts[-1].at + (
            min(15 * 2 ** (len(posts) - 1), 240) if posts[-1].status == "hang" else session.latency + MIN_LATENCY
        )
        retry, window_end = failed + min(2 ** (len(posts) - 1), 30), posts[0].at + 300
        stopping = max(failed, self.stopping_since(session))
        if posts[-1].status in (400, 413) and posts[-1].events == posts[0].events:
            due = failed
        elif posts[-1].status == 200 or is_fatal(posts[-1].status) or window_end <= stopping < retry:
            return None
        else:
            due = retry if retry <= stopping else min(retry, window_end)
        received = due + session.latency / 2
        return due if received < self.stopped_by_app_at(session) + 30 else None

    @override
    def tool_started(self, session: FakeSession, id: str) -> None:
        state = session.calls[id]
        allowed = state.call.permission == "allow" or [row["result"] for row in state.confirmations][:1] == ["allow"]
        self.check(session, allowed, f"ran {id}, which the server does not allow")
        self.check(session, id in self.runnable(session), f"ran {id}, which is not waited on and confirmed")
        running = self.unposted(session)
        self.check(session, self.within_limits(session, running, id), f"ran {id} over a limit on concurrent calls")
        self.check(session, self.stopping_since(session) == math.inf, f"ran {id} while stopping")
        self.check(session, session.view in session.streams, f"ran {id} while disconnected")
        if self.up_to_date(session):
            self.check(session, id in self.startable(session, running), f"ran {id} before an older call")

    @override
    def tool_ended(self, session: FakeSession, id: str) -> None:
        assert session.view is not None
        started = next((at for at, started in session.trace.starts if started == id), 0)
        due = self.stopping_since(session) <= session.now() or math.isclose(session.now(), started + 325)
        due = due or not session.view.in_order or self.resolved(session, id)
        self.check(session, due or session.trace.tool_ends[id][1] == "finished", f"cancelled {id} for no reason")

    @override
    def yielded(self, session: FakeSession, call: DispatchedToolCall) -> None:
        id, state = call.tool_use_id, session.calls[call.tool_use_id]
        permission = self.permission(session, state)
        confirmation = None if state.shown_permission in (None, "allow") else permission
        self.check(session, (call.event.id, call.name) == (id, state.call.name), f"wrong event for {id}")
        if id in self.unyielded(session):
            posts = [post for post in session.trace.posts if target(post.events[0]) == id]
            self.check(session, posts or self.was_terminated(session, id), f"did not post the result of {id}")
            posted = bool(posts) and posts[-1].status == 200
            result = posts[-1 if posted else 0].events[0] if posts else cast(Any, call.result)
            expected = (result, result["is_error"], posted, confirmation)
        else:
            self.check(
                session, state in self.unhandled(session), f"yielded {id}, which is not waited on or was handled"
            )
            self.check(session, session.must_stop_at == math.inf, f"yielded {id} while stopping")
            unowned = permission == "allow" and call.name not in OWNED
            self.check(session, permission == "deny" or unowned, f"skipped {id}, which is unconfirmed or should run")
            expected = (None, False, False, confirmation)
        actual = (call.result, call.is_error, call.posted, call.confirmation)
        self.check(session, actual == expected, f"yielded {actual} for {id} instead of {expected}")

    @override
    def stream_closed(self, session: FakeSession, stream: Connection) -> None:
        self.closed.append(stream)
        for_the_countdown = stream is session.view and not stream.ended and self.stopping_since(session) == math.inf
        if for_the_countdown and stream.in_order:
            end = self.countdown_end(session)
            on_time = math.isclose(session.now(), max(end, stream.listed_at), abs_tol=MIN_LATENCY / 2)
            self.check(session, on_time, f"closed the stream, but the countdown ends at {end}")
            if stream.retrieved_at >= end:
                self.reads_after_countdown.append(stream)

    @override
    def before_step(self, session: FakeSession) -> None:
        running = set(session.trace.started) - session.trace.tool_ends.keys()
        self.check(session, not running or self.stopping_since(session) >= session.now(), "ran a tool while stopping")
        if session.trace.exited <= session.now() or self.stopping_since(session) < math.inf:
            return
        if session.view is not None and session.view.in_order:
            resolved = [id for id in running if self.resolved(session, id)]
            self.check(session, not resolved, f"has not cancelled {resolved}")
        if session.view in session.streams and session.view.in_order:
            self.check(session, session.now() <= self.countdown_end(session), "read the stream past the countdown")
        if not self.up_to_date(session):
            return
        for state in self.unhandled(session):
            permission = self.permission(session, state)
            waits = permission == "unconfirmed" or (permission == "allow" and state.call.name in OWNED)
            self.check(session, waits, f"has not yielded {state.call.id}")
        startable = self.startable(session, self.unyielded(session)) if session.view in session.streams else []
        self.check(session, not startable, f"has not started {startable}")

    @override
    def finished(self, session: FakeSession) -> None:
        trace = session.trace
        for id in set(trace.started):
            self.check_posts(session, id)
        self.check(
            session,
            {target(post.events[0]) for post in trace.posts} <= set(trace.started),
            "posted for a call that did not run",
        )
        self.check(session, trace.cancelled is not None or not self.unyielded(session), "did not yield a call it ran")
        self.check(session, trace.exited <= self.stopped_by_app_at(session) + 30, "delayed the consumer for over 30s")
        refused = any(request.kind != "send" and is_fatal(request.status) for request in trace.requests)
        raised = trace.error is not None
        self.check(session, trace.ended is None or raised == refused, f"raised {trace.error} as iteration ended")

        self.check_reconnects(session)
        reads = [request.at for request in trace.requests if request.kind != "send"]
        self.check(session, max(reads, default=0) <= self.stopping_since(session), "read the session while stopping")

        if trace.ended is not None and session.must_stop_at == math.inf:
            self.check_idle_stop(session)
        if trace.ended is None and trace.cancelled is not None and trace.cancelled >= self.until:
            live = session.state == "live" and session.must_stop_at == math.inf
            self.check(session, live, "did not stop when the session ended")
            self.check(
                session,
                self.up_to_date(session) and not self.unyielded(session),
                "did not read every event and yield every call",
            )
            idle = self.turn_ending_idle(session.log) and session.status() == "idle" and not self.runnable(session)
            self.check(session, not (idle and self.max_idle is not None), "did not stop when idle")

    def check_posts(self, session: FakeSession, id: str) -> None:
        state = session.calls[id]
        posts = [post for post in session.trace.posts if target(post.events[0]) == id]
        kind = "user.custom_tool_result" if state.call.custom else "user.tool_result"
        alone = (posts or self.was_terminated(session, id)) and all(len(post.events) == 1 for post in posts)
        self.check(session, alone, f"did not post the result of {id} alone")
        self.check(session, all(post.events[0]["type"] == kind for post in posts), f"wrong result type for {id}")
        for n, (before, after) in enumerate(itertools.pairwise(posts), 1):
            replaced = before.status in (400, 413) and before.events == posts[0].events
            self.check(session, replaced == (before.events != after.events), f"changed the result of {id}")
            due = self.next_attempt(session, posts[:n])
            on_time = due is not None and math.isclose(after.at, due, abs_tol=MIN_LATENCY / 2)
            self.check(session, on_time, f"posted the result of {id} again at {after.at} instead of {due}")
        self.check(
            session, not posts or self.next_attempt(session, posts) is None, f"stopped retrying the result of {id}"
        )

    def check_reconnects(self, session: FakeSession) -> None:
        streams, backoff = iter(self.closed), 0.5
        opens = [request for request in session.trace.requests if request.kind == "stream"]
        for before, after in itertools.pairwise(opens):
            stream = next(streams) if before.status == 200 else None
            closed = stream.closed_at if stream else before.at + session.latency + MIN_LATENCY
            backoff = 0.5 if stream and stream.streamed else backoff
            on_time = math.isclose(after.at, closed + backoff, abs_tol=MIN_LATENCY / 2)
            self.check(session, on_time, f"reconnected at {after.at} instead of {closed + backoff}")
            self.check(
                session,
                stream not in self.reads_after_countdown,
                "did not stop after a read that began after the countdown",
            )
            backoff = min(2 * backoff, 10)

    def check_idle_stop(self, session: FakeSession) -> None:
        assert session.view is not None
        self.check(session, session.view.session_status == "idle", "stopped while the session was running")
        none_left = not session.view.in_order or not self.runnable(session)
        self.check(session, none_left, "stopped with a call left to run")
        self.check(session, session.trace.requests[-1].kind == "list", "stopped without reading the history again")
        self.check(session, session.view.retrieved_at >= self.countdown_end(session), "stopped early")


def ending(data: st.DataObject, at: float) -> list[Step]:
    steps: list[Step] = []
    for thread in (PRIMARY, CHILD):
        queue = [Call(f"last_{n}_{thread}", thread=thread, seconds=10) for n in range(data.draw(st.integers(0, 2)))]
        steps += [(at, "emit_calls", *queue)] * bool(queue) + [(at, "require_action", thread)]
    last = data.draw(st.one_of(*map(st.sampled_from, [UNUSUAL_ACTIONS, ENDINGS, RARE, [("cancel_consumer",)]])))
    return [*steps, (at + 5, *last)]


def reconnects(data: st.DataObject, steps: list[Step]) -> list[Step]:
    return [(at + 10, *data.draw(st.sampled_from(RECONNECTS))) for at, *_ in steps if data.draw(st.booleans())]


def observable(trace: Trace) -> object:
    yields = [(at, replace(call, event=call.event.id)) for at, call in trace.yields]  # pyright: ignore[reportArgumentType]
    return trace.starts, trace.posts, yields, trace.ended


@settings(quick, max_examples=450)
@given(
    data=st.data(),
    server=st.sampled_from([*[{}, {"async_tools": "enabled"}] * 2, {"async_tools": "disabled"}, {"self_hosted": True}]),
    max_idle=st.sampled_from([20, 20, 3, None]),
    limit=st.sampled_from([(1, 1), (2, 2), (None, math.inf)]),
    latency=st.sampled_from([0, 0.5, 2]),
    page_size=st.sampled_from([8, 1000]),
    custom_permissions=st.booleans(),
    lists_pending=st.sampled_from([True, True, False]),
)
def test_oracle_finds_no_violation_in_any_schedule_of_actions_and_faults(
    data: st.DataObject,
    server: dict[str, Any],
    max_idle: float | None,
    limit: tuple[int | None, float],
    **options: Any,
) -> None:
    max_concurrent_calls, max_calls = limit
    scheduled = schedule(
        data, [*[PROGRESS] * 40, *[UNUSUAL_ACTIONS] * 12, *[FAULTS] * 8, RARE], [*[0.25, 1, 5] * 4, 30, 700]
    )
    end = scheduled[-1][0]
    steps = [*scheduled, *ending(data, end)]
    oracle = Oracle(max_idle, until=end + RECOVERY_TIME, max_calls=max_calls)

    trace = run(
        steps,
        until=oracle.until,
        skip_disabled=True,
        observer=oracle,
        max_idle=max_idle,
        max_concurrent_calls=max_concurrent_calls,
        **server,
        **options,
    )

    note(f"steps={trace.steps}")
    assert oracle.violations == []


@settings(quick, max_examples=200)
@given(data=st.data(), async_tools=st.sampled_from([None, "enabled"]))
def test_reconnects_and_repeated_events_change_nothing_that_is_observable(
    data: st.DataObject, async_tools: str | None
) -> None:
    # A reconnect must tell the runner nothing new, so the history has no pending input and every ending is published.
    steps = schedule(data, [*[PROGRESS] * 40, *[UNUSUAL_ACTIONS] * 12, PUBLISHED_ENDINGS], [40])
    options: dict[str, Any] = {
        "skip_disabled": True,
        "max_idle": None,
        "lists_pending": False,
        "async_tools": async_tools,
    }
    until = steps[-1][0] + 500
    plain = run(steps, until=until, **options)
    # A queued call waits for the reconnect, which takes at most 10 seconds.
    added = [
        step for step in reconnects(data, plain.steps) if not any(0 <= at - step[0] <= 11 for at, _ in plain.starts)
    ]

    reconnected = run([*plain.steps, *added], until=until, **options)

    note(f"steps={plain.steps} added={added}")
    assert observable(reconnected) == observable(plain)


class Scripted:
    def __init__(self, actions: Sequence[Step], client: AsyncAnthropic, session_id: str, *, tools: list[Tool]) -> None:
        self.actions, self.sessions, self.session_id, self.tool = actions, client.beta.sessions, session_id, tools[0]
        self.connection = AsyncExitStack()
        self.close, self.sleep = self.connection.aclose, anyio.sleep

    async def perform(self) -> None:
        async with self.connection:
            for action, *args in self.actions:
                with suppress(APIStatusError):
                    await getattr(self, action)(*args)

    async def connect(self) -> None:
        await self.connection.enter_async_context(await self.sessions.events.stream(self.session_id))
        await self.sessions.retrieve(self.session_id)
        await self.sessions.events.list(self.session_id, limit=1000)

    async def call(self, id: str, seconds: float = 0, cancel_after: float = math.inf) -> None:
        with anyio.move_on_after(cancel_after, shield=True):
            await self.tool.call({"id": id, "seconds": seconds, "output": "ok"})

    async def post(self, event: Any) -> None:
        await self.sessions.events.send(self.session_id, events=[event])


def performing(*actions: Step) -> dict[str, Any]:
    return {"runner": partial(Scripted, actions), "consumer": Scripted.perform}


def yielding(*copies: dict[str, Any], delay: float = 0) -> dict[str, Any]:
    async def runner(*args: Any, **options: Any) -> AsyncIterator[DispatchedToolCall]:
        async for call in SessionToolRunner(*args, **options):
            await anyio.sleep(delay)
            for fields in copies:
                yield replace(call, **fields)

    return {"runner": runner, "max_idle": 20}


def violations(steps: list[Step], max_calls: int = 1, *, until: float = 100, **options: Any) -> str:
    oracle = Oracle(max_idle=20, until=until, max_calls=max_calls)
    run(steps, until=until, observer=oracle, **options)
    return "\n".join(oracle.violations)


A, B, CHILD_A, UNOWNED_A = Call("a"), Call("b"), Call("a", thread=CHILD), Call("a", "other_clients_tool")
ASK_A, DENY_A, APPS_A = Call("a", permission="ask"), Call("a", permission="deny"), replace(UNOWNED_A, custom=True)
DENIED_A: list[Step] = [*requiring_action(ASK_A), (0, "confirm", "a", "deny")]
DENIED_CHILD_A: list[Step] = [*requiring_action(replace(ASK_A, thread=CHILD)), (0, "confirm", "a", "deny")]
ENDED_TURN: list[Step] = [(0, "start_turn"), (0, "end_turn")]
TWO_THREADS: list[Step] = [*requiring_action(Call("c", thread=CHILD)), (0, "emit_calls", A, B)]
CONNECT, CLOSE, SLEEP_FOREVER = ("connect",), ("close",), ("sleep", math.inf)
CALL_A, CALL_B, CALL_C = ("call", "a"), ("call", "b"), ("call", "c")
RESULT_OF_A = {"type": "user.tool_result", "tool_use_id": "a"}
POST_A = ("post", RESULT_OF_A)
UNCHANGED: dict[str, Any] = {}


@pytest.mark.parametrize(
    "steps, actions, violation",
    [
        (requiring_action(ASK_A), [CONNECT, CALL_A], "ran a, which the server does not allow"),
        ([*requiring_action(A), (0, "interrupt")], [CONNECT, CALL_A], "ran a, which is not waited on"),
        ([*requiring_action(CHILD_A), (0, "terminate_thread")], [CONNECT, CALL_A], "ran a, which is not waited on"),
        (requiring_action(A, B), [CONNECT, CALL_A, CALL_B], "ran b over a limit on concurrent calls"),
        (
            [
                *running(CHILD),
                (0, "terminate_thread"),
                (0, "resume_terminated_thread"),
                (0, "emit_calls", CHILD_A, replace(B, thread=CHILD)),
                (0, "require_action", CHILD),
            ],
            [CONNECT, CALL_A, CALL_B],
            "ran b over a limit on concurrent calls",
        ),
        ([*requiring_action(A), (0, "archive")], [CONNECT, CALL_A], "ran a while stopping"),
        (requiring_action(A, B), [CONNECT, CALL_B], "ran b before an older call"),
        (requiring_action(ASK_A, B), [CONNECT, CALL_B], "ran b, which is not waited on"),
        ([*requiring_action(APPS_A, B), (1, "send_message")], [CONNECT, SLEEP_FOREVER], "has not started ['b']"),
        ([*requiring_action(A), (1, "send_message")], [CONNECT, SLEEP_FOREVER], "has not started ['a']"),
        (
            [*running(PRIMARY), (0, "emit_calls", replace(A, name="lookup", custom=True)), (1, "send_message")],
            [CONNECT, SLEEP_FOREVER],
            "has not started ['a']",
        ),
        (requiring_action(A), [CONNECT, (*CALL_A, 10, 5)], "cancelled a for no reason"),
        (
            [*requiring_action(CHILD_A), (0, "exhaust_retries", CHILD)],
            [CONNECT, (*CALL_A, 10, 5)],
            "cancelled a for no reason",
        ),
        (
            [*requiring_action(A), (0, "interrupt"), (1, "send_message")],
            [CONNECT, (*CALL_A, 10)],
            "has not cancelled ['a']",
        ),
        (
            [*requiring_action(CHILD_A), (0, "terminate_thread"), (1, "send_message")],
            [CONNECT, (*CALL_A, 10)],
            "has not cancelled ['a']",
        ),
        (
            [*requiring_action(A), (1, "cancel_consumer"), (2, "send_message")],
            [CONNECT, (*CALL_A, 10)],
            "ran a tool while stopping",
        ),
        ([*requiring_action(A), (1, "cancel_consumer")], [CONNECT, (*CALL_A, 40)], "delayed the consumer for over 30s"),
        ([(0, "fail", "get", 403)], [CONNECT], "raised None as iteration ended"),
        (requiring_action(A), [CONNECT, POST_A], "posted for a call that did not run"),
        (requiring_action(A), [CONNECT, CALL_A], "did not post the result of a alone"),
        (
            requiring_action(A),
            [CONNECT, CALL_A, ("post", {"type": "user.custom_tool_result", "custom_tool_use_id": "a"})],
            "wrong result type for a",
        ),
        (
            [*requiring_action(A), (0, "fail", "send", 503)],
            [CONNECT, CALL_A, POST_A, ("sleep", 1), ("post", {**RESULT_OF_A, "is_error": True})],
            "changed the result of a",
        ),
        (
            [*requiring_action(A), (0, "fail", "send", 503)],
            [CONNECT, CALL_A, POST_A],
            "stopped retrying the result of a",
        ),
        ([(0, "archive")], [CONNECT, CLOSE, ("sleep", 0.5), CONNECT], "read the session while stopping"),
        ([], [CONNECT, CLOSE, CONNECT], "reconnected at"),
        ([(1, "archive", False)], [CONNECT, SLEEP_FOREVER], "did not stop when the session ended"),
        ([(1, "start_turn")], [CONNECT, SLEEP_FOREVER], "did not read every event and yield every call"),
        (running(PRIMARY), [CONNECT], "stopped while the session was running"),
        (requiring_action(A), [CONNECT], "stopped with a call left to run"),
        (ENDED_TURN, [CONNECT, POST_A], "stopped without reading the history again"),
        (
            ENDED_TURN,
            [CONNECT, ("sleep", 20), CLOSE, ("sleep", 0.5), CONNECT, CLOSE, ("sleep", 1), CONNECT],
            "did not stop after a read that began after the countdown",
        ),
    ],
)
def test_oracle_reports_a_wrong_action(steps: list[Step], actions: list[Step], violation: str) -> None:
    assert violation in violations(steps, **performing(*actions))


@cases(
    "max_calls, actions, violation",
    over_the_limit=(1, [CONNECT, CALL_C, CALL_A], "ran a over a limit on concurrent calls"),
    same_thread=(3, [CONNECT, CALL_A, CALL_B], "ran b over a limit on concurrent calls"),
    older_call_of_another_thread=(1, [CONNECT, CALL_A], "ran a before an older call"),
    older_call_of_the_thread=(3, [CONNECT, CALL_B], "ran b before an older call"),
    another_thread_within_the_limit=(2, [CONNECT, CALL_C, SLEEP_FOREVER], "has not started ['a']"),
)
def test_oracle_reports_a_wrong_action_with_calls_of_two_threads(
    max_calls: int, actions: list[Step], violation: str
) -> None:
    assert violation in violations(TWO_THREADS, max_calls, **performing(*actions))


@pytest.mark.parametrize("first, second", [(CALL_C, CALL_A), (CALL_A, CALL_C)])
def test_oracle_lets_calls_of_two_threads_start_in_either_order(first: Step, second: Step) -> None:
    assert "s: ran " not in violations(TWO_THREADS, 2, **performing(CONNECT, first, second))


@pytest.mark.parametrize(
    "steps, options, violation",
    [
        (requiring_action(A), yielding(UNCHANGED, UNCHANGED), "yielded a, which is not waited on or was handled"),
        (requiring_action(A), yielding({"name": "other"}), "wrong event for a"),
        (requiring_action(A), yielding({"posted": False}), "for a instead of"),
        ([*requiring_action(A), (1, "terminate")], yielding(), "did not yield a call it ran"),
        ([*requiring_action(UNOWNED_A), (1, "send_message")], yielding(), "has not yielded a"),
        ([*DENIED_A, (0, "process_input"), (1, "send_message")], yielding(), "has not yielded a"),
        ([*requiring_action(DENY_A, B), (0, "interrupt"), (1, "send_message")], yielding(), "has not yielded a"),
        (
            [*DENIED_CHILD_A, (1, "terminate_thread")],
            yielding(UNCHANGED, delay=5),
            "yielded a, which is not waited on or was handled",
        ),
        ([*requiring_action(UNOWNED_A), (1, "terminate")], yielding(UNCHANGED, delay=5), "yielded a while stopping"),
    ],
)
def test_oracle_reports_a_wrong_yield(steps: list[Step], options: dict[str, Any], violation: str) -> None:
    assert violation in violations(steps, **options)


@pytest.mark.parametrize(
    "steps, options, violation",
    [
        (ENDED_TURN, {"max_idle": 10}, "closed the stream, but the countdown ends at 20"),
        (ENDED_TURN, {"max_idle": 10}, "stopped early"),
        ([*ENDED_TURN, (30, "send_message")], {"max_idle": 40}, "read the stream past the countdown"),
        (ENDED_TURN, {"max_idle": None}, "did not stop when idle"),
        (requiring_action(A), {"tools": []}, "skipped a, which is unconfirmed or should run"),
        ([*requiring_action(A), (0, "fail", "send", 503)], {"jitter": 0}, "posted the result of a again at 0.5"),
    ],
)
def test_oracle_reports_a_runner_with_other_settings_than_it_expects(
    steps: list[Step], options: dict[str, Any], violation: str
) -> None:
    assert violation in violations(steps, **options)


@cases(
    "then",
    call_listed_again_after_the_last_reads=[(26.2, "update_session_status")],
    resolved_call_listed_when_the_idle_of_its_thread_was_lost=[(5, "lose", 2), (5, "interrupt")],
)
def test_oracle_checks_the_runner_against_the_events_it_was_given(then: list[Step]) -> None:
    early_end = [*requiring_action(CHILD_A), (0, "end_turn"), (0, "emit_early_end_turn")]

    assert violations([*early_end, *then], max_idle=20, latency=1) == ""


def test_oracle_lets_a_tool_run_at_the_instant_at_which_the_consumer_is_cancelled() -> None:
    steps = [*requiring_action(Call("a", seconds=10)), (1, "cancel_consumer"), (1, "send_message")]

    assert violations(steps, max_idle=20) == ""


def waiting_on_both_threads(calls: int, **fields: Any) -> list[Step]:
    of_child, of_primary = (
        [Call(f"{n}_{thread}", thread=thread, **fields) for n in range(calls)] for thread in (CHILD, PRIMARY)
    )
    return [*requiring_action(*of_child), (0, "emit_calls", *of_primary), (0, "require_action")]


def test_oracle_lets_calls_start_once_the_tools_of_a_terminated_thread_have_ended() -> None:
    steps = [*waiting_on_both_threads(2, name="lookup", custom=True, seconds=10), (1, "terminate_thread")]

    assert violations(steps, 2, max_idle=20, max_concurrent_calls=2, async_tools="enabled") == ""


def test_recovery_time_is_enough_for_queues_of_slow_calls_and_many_failed_posts() -> None:
    steps = [*waiting_on_both_threads(4, seconds=400), *[(1, "fail", "send", 503, 15)] * 2]

    assert violations(steps, until=1 + RECOVERY_TIME, max_idle=20) == ""


def test_oracle_expects_no_call_to_run_once_events_are_reordered_after_the_last_read() -> None:
    resolved = [*requiring_action(CHILD_A), (0, "terminate_thread"), (0, "interrupt")]
    steps = [*resolved, (1, "reorder"), (1, "interrupt"), (1, "interrupt")]

    assert "left to run" not in violations(steps, **performing(CONNECT, ("sleep", 2)))


def test_oracle_expects_no_yield_for_a_denial_that_follows_the_result_of_the_call() -> None:
    steps = [*DENIED_A, (0, "interrupt"), (1, "send_message")]

    assert violations(steps, **yielding()) == ""


@settings(quick, max_examples=10)
@given(data=st.data())
def test_schedule_applies_only_actions_of_its_kinds_after_its_first_steps(data: st.DataObject) -> None:
    steps = schedule(data, [[("emit_other_event", "x"), ("emit_other_event", "y"), ("emit_other_event", "z")]], [1])

    trace = run(steps, until=100)

    live = {action for at, action, *_ in trace.steps if 0 < at < 100}
    assert live == {"emit_other_event"}


@settings(quick, max_examples=10)
@given(data=st.data())
def test_schedule_gives_each_call_its_own_id(data: st.DataObject) -> None:
    steps = schedule(data, [PROGRESS], [1])

    trace = run(steps, until=100, skip_disabled=True, tools=[])

    ids = [call.id for _, action, *calls in trace.steps if action == "emit_calls" for call in calls]
    assert len(set(ids)) == len(ids)


@cases(
    "difference",
    no_start=[(0, "send_result", "a")],
    another_post=[(0, "fail", "send", 503)],
    end=[(5, "terminate")],
)
def test_runs_that_behave_differently_are_observably_different(difference: list[Step]) -> None:
    plain = run(requiring_action(A))

    other = run([*requiring_action(A), *difference])

    assert observable(other) != observable(plain)
