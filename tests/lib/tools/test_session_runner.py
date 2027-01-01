from __future__ import annotations

import os
import sys
import time
import asyncio
import logging
import itertools
import threading
import importlib.util
from typing import Any, cast
from pathlib import Path
from contextlib import asynccontextmanager
from dataclasses import replace
from collections.abc import Callable, Awaitable, AsyncIterable, AsyncIterator

import anyio
import httpx2
import pytest
import anyio.to_thread
import anyio.from_thread
from pytest import param

from anthropic import NotGiven, NotFoundError, AnthropicError, AsyncAnthropic, not_given, beta_async_tool
from anthropic.lib import environments
from anthropic._compat import PYDANTIC_V1
from anthropic.lib.tools import ToolError
from anthropic.types.beta import BetaManagedAgentsAgentToolConfig
from anthropic.lib.environments import SessionToolRunner, DispatchedToolCall
from anthropic.types.beta.sessions import (
    BetaManagedAgentsSessionEvent,
    BetaManagedAgentsStreamSessionEvents,
    beta_managed_agents_session_status_idle_event as session_idle,
    beta_managed_agents_session_thread_status_idle_event as thread_idle,
)
from anthropic.lib.tools.agent_toolset import BASH_DEFAULT_TIMEOUT, BashSession, AgentToolContext, beta_bash_tool

from . import _fake_sessions_api
from ._fake_sessions_api import (
    MCP,
    CHILD,
    IMAGE,
    GRADER,
    PRIMARY,
    MIN_LATENCY,
    TOOL_OVERHEAD,
    Call,
    Step,
    Tool,
    SyncTool,
    run,
    cases,
    timed,
    target,
    raising,
    running,
    returning,
    wait_until,
    once_started,
    once_cancelled,
    requiring_action,
)
from .test_agent_toolset import COMMAND_NOT_RUN, is_running
from ...test_open_telemetry import type_names

A, B = Call("a", "bash"), Call("b", "bash")
A_FOR_10S = Call("a", seconds=10)
ASK_A, ASK_B = Call("a", permission="ask"), Call("b", permission="ask")
CUSTOM_A, CUSTOM_B = Call("a", "lookup", custom=True), Call("b", "lookup", custom=True)
CHILD_A, CHILD_B = Call("a", thread=CHILD), Call("b", thread=CHILD)
CHILD_A_FOR_10S = Call("a", thread=CHILD, seconds=10)
CHILD_CUSTOM_A = replace(CUSTOM_A, thread=CHILD)
UNOWNED_A, UNOWNED_B = Call("a", "other_clients_tool"), Call("b", "other_clients_tool")
UNOWNED_CHILD_A = Call("a", "other_clients_tool", CHILD)
CHILD_ASK_A = Call("a", thread=CHILD, permission="ask")
DENY_A = Call("a", permission="deny")
REFUSED_A = replace(CUSTOM_A, permission="deny")
APPS_A = Call("a", "other_clients_tool", custom=True)
SERVERS_A = Call("a", "web_fetch", by_server=True)
MCP_ASK_A = Call("a", "lookup", by_server=True, permission="ask", extra=MCP)
TIMED_OUT = "tool 'bash' timed out"
STOPPED = "tool 'bash' was stopped, and may have already done some or all of its work"
ENDED_TURN: list[Step] = [(0, "start_turn"), (0, "end_turn")]
IDLE_WHILE_A_SUBAGENT_RUNS: list[Step] = [*running(CHILD), (0, "exhaust_retries")]

IN_HISTORY_OR_LIVE = pytest.mark.parametrize("at", [0, 1], ids=["in_history", "live"])
ON_A_REAL_CLOCK = pytest.mark.parametrize(
    "backend",
    ["asyncio", param("trio", marks=pytest.mark.skipif(not importlib.util.find_spec("trio"), reason="no trio"))],
)


def about(seconds: float | list[float]) -> object:
    return pytest.approx(seconds, abs=0.05)  # pyright: ignore[reportUnknownMemberType]


def text(value: object) -> dict[str, object]:
    return {"type": "text", "text": value}


def content(call: DispatchedToolCall) -> Any:
    return cast(Any, call.result)["content"]


def for_10s(call: Call) -> Call:
    return replace(call, seconds=10)


def emitting(*calls: Call) -> list[Step]:
    return [*running(calls[0].thread), (1, "emit_calls", *calls)]


def in_one_chunk(call: Call) -> list[Step]:
    return [(0, "start_turn"), (1, "deliver_in_one_chunk"), (1, "emit_calls", call)]


def new_turn_with(call: Call) -> list[Step]:
    return [(1, "start_turn", call.thread), (1, "emit_calls", call)]


def cleaning_up_for(seconds: float, seen: list[str]) -> Callable[[Any], Awaitable[Any]]:
    async def fn(_input: object) -> None:
        try:
            await anyio.sleep_forever()
        finally:
            with anyio.CancelScope(shield=True):
                await anyio.sleep(seconds)
            seen.append("cleaned up")

    return fn


def setting(name: str, value: object) -> Callable[[SessionToolRunner], Awaitable[None]]:
    async def consumer(runner: SessionToolRunner) -> None:
        async for _ in runner:
            setattr(runner, name, value)

    return consumer


async def stop_at_the_first_call(runner: SessionToolRunner) -> None:
    iterator: Any = aiter(runner)
    await anext(iterator)
    await iterator.aclose()


async def until_done_twice(runner: SessionToolRunner) -> None:
    await runner.until_done()
    await runner.until_done()


@IN_HISTORY_OR_LIVE
@cases(
    "call, result",
    builtin=(A, {"type": "user.tool_result", "tool_use_id": "a"}),
    custom=(CUSTOM_A, {"type": "user.custom_tool_result", "custom_tool_use_id": "a"}),
)
def test_call_that_the_session_waits_on_runs_and_its_result_is_posted(
    call: Call, result: dict[str, Any], at: float
) -> None:
    steps = requiring_action(call, at=at)

    trace = run(steps, tools=[Tool(call.name, returning("done"))])

    [post] = trace.posts
    assert post.events == [{**result, "is_error": False, "content": [text("done")]}]


@pytest.mark.parametrize("call", [A, CUSTOM_A], ids=["builtin", "custom"])
def test_call_that_ran_is_yielded_with_its_event_and_the_posted_result(call: Call) -> None:
    trace = run(requiring_action(call))

    [dispatched] = trace.calls
    [result] = cast(Any, trace.posts[0].events)
    assert dispatched.event.id == call.id
    assert dispatched == DispatchedToolCall(
        event=dispatched.event, result=result, tool_use_id=call.id, name=call.name, is_error=False, posted=True
    )


def test_calls_run_one_at_a_time_oldest_first() -> None:
    child_calls = Call("c", thread=CHILD, seconds=5), Call("d", thread=CHILD)
    steps = [
        *running(CHILD),
        (0, "emit_calls", replace(ASK_A, seconds=1), B),
        (1, "emit_calls", *child_calls),
        (2, "confirm", "a", "allow"),
        (2, "process_input"),
    ]

    trace = run(steps)

    assert trace.started_at == [(1, "c"), (6, "a"), (7, "b"), (7, "d")]


def test_slow_consumer_does_not_delay_tools() -> None:
    calls = [Call(f"call_{n}") for n in range(200)]

    trace = run(requiring_action(*calls), consumer_seconds=500, until=10)

    assert len(trace.started) == 200


C_AND_D_THEN_A_AND_B: list[Step] = [
    *requiring_action(Call("c", thread=CHILD, seconds=20), Call("d", thread=CHILD)),
    (0, "emit_calls", A_FOR_10S, B),
]


@pytest.mark.parametrize("limit", [2, None])
def test_calls_of_different_threads_run_concurrently_and_in_order_inside_a_thread(limit: int | None) -> None:
    trace = run(C_AND_D_THEN_A_AND_B, max_concurrent_calls=limit)

    assert sorted(trace.started_at) == [(0, "a"), (0, "c"), (10, "b"), (20, "d")]


@cases(
    "limit, started_at",
    one=(1, [(0, "c"), (20, "a"), (30, "g")]),
    two=(2, [(0, "a"), (0, "c"), (10, "g")]),
    no_limit=(None, [(0, "a"), (0, "c"), (1, "g")]),
)
def test_call_over_the_limit_waits_for_a_running_call(limit: int | None, started_at: list[tuple[float, str]]) -> None:
    two_threads = [*requiring_action(Call("c", thread=CHILD, seconds=20)), (0, "emit_calls", A_FOR_10S)]
    third_thread = [
        (1, "continue_without_results"),
        (1, "start_turn", GRADER),
        (1, "emit_calls", Call("g", thread=GRADER)),
    ]

    trace = run([*two_threads, *third_thread], max_concurrent_calls=limit)

    assert sorted(trace.started_at) == started_at


def test_failing_post_delays_only_the_calls_of_its_thread() -> None:
    steps = [*requiring_action(CHILD_A, CHILD_B), (0, "fail", "send", 503), (0.5, "emit_calls", Call("c"))]

    trace = run(steps, max_concurrent_calls=2)

    assert trace.started_at == [(0, "a"), (0.5, "c"), (1, "b")]


@pytest.mark.parametrize("stop, yielded", [("terminate", ["a", "c"]), ("cancel_consumer", [])])
def test_all_running_tools_are_cancelled_and_queued_calls_never_start_once_stopping(
    stop: str, yielded: list[str]
) -> None:
    trace = run([*C_AND_D_THEN_A_AND_B, (1, stop)], max_concurrent_calls=2)

    assert sorted(trace.started) == ["a", "c"]
    assert trace.tool_ends == {"a": (about(1), "cancelled"), "c": (about(1), "cancelled")}
    assert sorted(trace.yielded) == yielded


async def await_cancelled_future() -> str:
    pending: asyncio.Future[str] = asyncio.get_running_loop().create_future()
    pending.cancel()
    return await pending


def test_tool_awaiting_a_cancelled_future_posts_an_error_and_releases_the_next_call() -> None:
    seen: list[str] = []

    async def lookup(input_: dict[str, str]) -> str:
        seen.append(input_["id"])
        if input_["id"] == "b":
            return "ok"
        return await await_cancelled_future()

    tool = Tool("lookup", lookup, close=lambda: seen.append("closed"))
    trace = run([*requiring_action(CUSTOM_A, CUSTOM_B), (1, "terminate")], tools=[tool], until=5)

    assert seen == ["a", "b", "closed"]
    assert trace.yielded == ["a", "b"]
    assert [call.is_error for call in trace.calls] == [True, False]
    assert trace.texts_sent("a") == ["tool 'lookup' was cancelled"]
    assert trace.texts_sent("b") == ["ok"]
    assert trace.statuses("send") == [200, 200]
    assert trace.ended == about(1)


@cases("then, sent", interrupted=([(1, "interrupt")], STOPPED), timed_out=([], TIMED_OUT))
def test_cancelled_future_during_tool_cleanup_preserves_the_stop_reason(then: list[Step], sent: str) -> None:
    async def cleanup(_input: object) -> str:
        try:
            await anyio.sleep_forever()
        except anyio.get_cancelled_exc_class():
            pass
        return await await_cancelled_future()

    trace = run([*requiring_action(A), *then], tools=[Tool("bash", cleanup)])

    assert trace.texts_sent("a") == [sent]


def test_only_the_tool_of_the_resolved_call_is_cancelled() -> None:
    trace = run([*C_AND_D_THEN_A_AND_B, (1, "interrupt", PRIMARY)], max_concurrent_calls=2)

    assert trace.tool_ends["a"] == (about(1), "cancelled")
    assert trace.tool_ends["c"] == (about(20), "finished")


def test_countdown_starts_when_the_last_of_the_running_calls_has_finished() -> None:
    steps = [*requiring_action(Call("c", thread=CHILD, seconds=20)), (0, "emit_calls", A_FOR_10S)]
    idle = [(1, "require_action"), (1, "exhaust_retries")]

    trace = run([*steps, *idle], max_concurrent_calls=2, max_idle=5)

    assert trace.ended == about(25.5)


def test_sync_tools_do_not_wait_for_the_default_thread_limiter() -> None:
    both_running = threading.Barrier(2)

    async def with_one_thread(runner: SessionToolRunner) -> None:
        anyio.to_thread.current_default_thread_limiter().total_tokens = 1
        await runner.until_done()

    tools = [SyncTool("bash", lambda _: str(both_running.wait(5)))]
    then = [wait_until(lambda trace: len(trace.posts) == 2), ("cancel_consumer",)]
    steps = [*requiring_action(CHILD_A), (0, "emit_calls", B), *timed(0.1, then)]

    trace = run(steps, backend="asyncio", tools=tools, consumer=with_one_thread, until=30, max_concurrent_calls=2)

    assert [post.events[0]["is_error"] for post in trace.posts] == [False, False]


@pytest.mark.parametrize("limit, borrowed", [(1, "1"), (2, "0"), (None, "0")])
def test_sync_tool_takes_a_thread_of_the_default_limiter_only_when_calls_run_one_at_a_time(
    limit: int | None, borrowed: str
) -> None:
    def borrowed_threads(_input: object) -> str:
        return str(anyio.from_thread.run_sync(anyio.to_thread.current_default_thread_limiter).borrowed_tokens)

    steps = [*requiring_action(A), (0, "exhaust_retries")]
    tools = [SyncTool("bash", borrowed_threads)]

    trace = run(steps, backend="asyncio", tools=tools, max_idle=0, until=30, max_concurrent_calls=limit)

    assert trace.texts_sent("a") == [borrowed]


@pytest.mark.parametrize("limit", [0, -1])
def test_limit_below_one_is_rejected_when_the_runner_is_built(async_client: AsyncAnthropic, limit: int) -> None:
    with pytest.raises(ValueError, match=rf"must be at least 1, or None for no limit \(got {limit}\)"):
        async_client.beta.sessions.events.tool_runner("sesn_1", tools=[], max_concurrent_calls=limit)


WITH_BASH = pytest.mark.skipif(PYDANTIC_V1 or sys.platform == "win32", reason="needs pydantic v2 and /bin/bash")


def bash(id: str, command: str, thread: str = PRIMARY) -> Call:
    return Call(id, thread=thread, extra={"input": {"command": command, "timeout_ms": 5000}})


def posted(id: str) -> Step:
    return wait_until(lambda trace: any(target(post.events[0]) == id for post in trace.posts))


@pytest.fixture
def shell(tmp_path: Path) -> list[Any]:
    return [beta_bash_tool(AgentToolContext(workdir=tmp_path))]


@WITH_BASH
@pytest.mark.parametrize("limit", [1, 2, None])
def test_threads_do_not_share_a_shell(shell: list[Any], limit: int | None) -> None:
    child_call = bash("c", "X=child; touch done", CHILD)
    primary_call = bash("a", "until [ -e done ]; do sleep 0.01; done; echo ${X:-unset}")
    then = [("emit_calls", primary_call), posted("a"), ("cancel_consumer",)]
    steps = [*requiring_action(child_call), *timed(0.3, then)]

    trace = run(steps, backend="asyncio", tools=shell, until=30, max_concurrent_calls=limit)

    assert trace.texts_sent("a")[0] == "unset"


@WITH_BASH
def test_resumed_thread_keeps_its_shell_between_calls(shell: list[Any]) -> None:
    resumed = [*running(CHILD), (0, "terminate_thread"), (0, "resume_terminated_thread")]
    first = [(0, "emit_calls", bash("c", "X=kept", CHILD)), (0, "require_action", CHILD)]
    second = [("continue_without_results", CHILD), ("emit_calls", bash("d", "echo ${X:-lost}", CHILD))]
    steps = [*resumed, *first, *timed(0.1, [posted("c"), *second, posted("d"), ("cancel_consumer",)])]

    trace = run(steps, backend="asyncio", tools=shell, until=30, max_concurrent_calls=2)

    assert trace.texts_sent("d")[0] == "kept"


@WITH_BASH
def test_interrupted_command_stops_and_later_commands_do_not_run(shell: list[Any], tmp_path: Path) -> None:
    interrupted = [wait_until(lambda _: (tmp_path / "started").exists()), ("interrupt",)]
    then = [("start_turn",), ("emit_calls", bash("b", "true"), bash("c", "true")), posted("c"), ("cancel_consumer",)]
    steps = [*requiring_action(bash("a", "sleep 60 > started")), *timed(0.1, interrupted + then)]

    trace = run(steps, backend="asyncio", tools=shell, until=30)

    assert trace.texts_sent("a") == [STOPPED]
    assert (trace.texts_sent("b"), trace.texts_sent("c")[0]) == ([COMMAND_NOT_RUN], COMMAND_NOT_RUN)


@WITH_BASH
def test_resumed_thread_is_refused_until_it_restarts_its_shell(shell: list[Any], tmp_path: Path) -> None:
    def resumed_with(*calls: Call) -> list[Step]:
        closed = wait_until(lambda _: not is_running((tmp_path / "pid").read_text().strip()))
        return [("terminate_thread",), closed, ("resume_terminated_thread",), ("emit_calls", *calls)]

    restart = Call("e", thread=CHILD, extra={"input": {"restart": True, "command": "echo $$ > pid; echo ${X:-fresh}"}})
    then = [
        posted("c"),
        *resumed_with(bash("d", "true", CHILD), restart),
        posted("e"),
        *resumed_with(bash("f", "true", CHILD)),
        posted("f"),
        ("cancel_consumer",),
    ]
    steps = [*requiring_action(bash("c", "X=stale; echo $$ > pid", CHILD)), *timed(0.1, then)]

    trace = run(steps, backend="asyncio", tools=shell, until=30)

    assert [trace.texts_sent(id)[0] for id in "def"] == [COMMAND_NOT_RUN, "fresh", COMMAND_NOT_RUN]


@WITH_BASH
def test_second_runner_with_the_same_tools_is_refused_until_it_restarts_the_shell(shell: list[Any]) -> None:
    restart = Call("c", extra={"input": {"restart": True, "command": "echo fresh"}})

    def steps(*calls: Call) -> list[Step]:
        return [*requiring_action(*calls), *timed(0.1, [posted(calls[-1].id), ("cancel_consumer",)])]

    run(steps(bash("a", "true")), backend="asyncio", tools=shell, until=30)
    trace = run(steps(bash("b", "true"), restart), backend="asyncio", tools=shell, until=30)

    assert (trace.texts_sent("b"), trace.texts_sent("c")) == ([COMMAND_NOT_RUN], ["fresh"])


@WITH_BASH
def test_restart_replaces_only_the_shell_of_the_calls_thread(shell: list[Any]) -> None:
    restart = Call("d", thread=CHILD, extra={"input": {"restart": True}})
    before = bash("c", "X=stale; until [ -e set ]; do sleep 0.01; done", CHILD)
    after = bash("e", "touch done; echo ${X:-fresh}", CHILD)
    primary_calls = bash("a", "X=kept; touch set; until [ -e done ]; do sleep 0.01; done"), bash("b", "echo $X")
    then = [posted("e"), posted("b"), ("cancel_consumer",)]
    steps = [*requiring_action(before, restart, after), (0, "emit_calls", *primary_calls), *timed(0.1, then)]

    trace = run(steps, backend="asyncio", tools=shell, until=30, max_concurrent_calls=2)

    assert (trace.texts_sent("e")[0], trace.texts_sent("b")[0]) == ("fresh", "kept")


@WITH_BASH
@ON_A_REAL_CLOCK
def test_shell_of_a_thread_is_closed_when_the_thread_terminates(shell: list[Any], backend: str) -> None:
    child_call = bash("c", "echo $$ > pid", CHILD)
    primary_call = bash("a", "until [ -s pid ] && ! kill -0 $(cat pid) 2>/dev/null; do sleep 0.01; done; echo closed")
    then = [posted("c"), ("terminate_thread",), posted("a"), ("cancel_consumer",)]
    steps = [*requiring_action(child_call), (0, "emit_calls", primary_call), *timed(0.1, then)]

    trace = run(steps, backend=backend, tools=shell, until=30, max_concurrent_calls=2)

    assert trace.texts_sent("a")[0] == "closed"


@WITH_BASH
def test_shell_of_a_terminated_thread_stays_open_until_the_result_of_its_call_is_posted(shell: list[Any]) -> None:
    posted_again_after_1s = [*requiring_action(bash("c", "X=kept", CHILD)), (0, "fail", "send", 503)]
    resumed = [posted("c"), ("terminate_thread",), ("resume_terminated_thread",)]
    then = [("emit_calls", bash("d", "echo ${X:-lost}", CHILD)), posted("d"), ("cancel_consumer",)]
    steps = [*posted_again_after_1s, *timed(0.1, [*resumed, *then])]

    trace = run(steps, backend="asyncio", tools=shell, until=30, max_concurrent_calls=2)

    assert trace.texts_sent("d")[0] == "kept"


@WITH_BASH
def test_shell_of_a_terminated_thread_stays_open_until_all_its_calls_have_finished(
    shell: list[Any], tmp_path: Path
) -> None:
    shell_was_running: list[bool] = []

    def returning_after(seconds: float) -> Callable[[Any], Awaitable[Any]]:
        async def fn(_input: object) -> str:
            with anyio.CancelScope(shield=True):
                await anyio.sleep(seconds)
            shell_was_running.append(is_running((tmp_path / "pid").read_text().strip()))
            return "done"

        return once_cancelled(fn)

    tools = [*shell, Tool("read", returning_after(0.1)), Tool("write", returning_after(0.5))]
    calls = bash("c", "echo $$ > pid", CHILD), Call("d", "read", CHILD), Call("e", "write", CHILD)
    then = [posted("c"), ("terminate_thread",), wait_until(lambda trace: len(trace.yields) == 3), ("cancel_consumer",)]
    steps = [*requiring_action(*calls), *timed(0.1, then)]

    run(steps, backend="asyncio", tools=tools, until=30, async_tools="enabled", max_concurrent_calls=None)

    assert shell_was_running == [True, True]


@WITH_BASH
@pytest.mark.parametrize(
    "consumer", [param(SessionToolRunner.until_done, id="first"), param(until_done_twice, id="second")]
)
def test_shell_is_closed_when_an_iteration_ends(
    shell: list[Any], consumer: Callable[[SessionToolRunner], Awaitable[None]]
) -> None:
    call = Call("a", extra={"input": {"restart": True, "command": "echo $$"}})
    steps = [*requiring_action(call), (0, "fail", "send", 403, 2), (0, "exhaust_retries")]

    trace = run(steps, backend="asyncio", tools=shell, consumer=consumer, until=30, max_idle=0)

    with pytest.raises(ProcessLookupError):
        os.kill(int(trace.texts_sent("a")[-1]), 0)


@WITH_BASH
@pytest.mark.parametrize(
    "then", [param([(0.3, "terminate_thread")], id="thread_terminates"), param([], id="iteration_ends")]
)
def test_shell_that_fails_to_close_neither_raises_nor_keeps_a_tool_open(
    shell: list[Any], then: list[Step], monkeypatch: pytest.MonkeyPatch
) -> None:
    close = BashSession.close

    async def close_and_fail(session: BashSession) -> None:
        await close(session)
        raise PermissionError("operation not permitted")

    monkeypatch.setattr(BashSession, "close", close_and_fail)
    closed: list[str] = []
    tools = [*shell, Tool("lookup", returning("ok"), close=lambda: closed.append("lookup"))]
    steps = [*requiring_action(bash("c", "true", CHILD)), *then]

    run(steps, backend="asyncio", tools=tools, until=1, max_concurrent_calls=2)

    assert closed == ["lookup"]


@cases(
    "call, custom_permissions",
    allowed=(A, True),
    allowed_custom=(CUSTOM_A, True),
    subagents_custom=(CHILD_CUSTOM_A, True),
    subagents_custom_with_no_permission=(CHILD_CUSTOM_A, False),
    grader=(Call("a", thread=GRADER), True),
)
def test_call_runs_before_any_idle_lists_it(call: Call, custom_permissions: bool) -> None:
    trace = run(emitting(call), custom_permissions=custom_permissions)

    assert trace.started_at == [(1, "a")]


@cases(
    "before, idle, start",
    thread_idle=([], (2, "require_action", PRIMARY, "sevt_not_a_call"), 2),
    session_idle=([(2, "lose")], (2, "require_action"), 3),
    idle_read_before_the_call=([(0.5, "reorder")], (2, "require_action"), 2),
)
def test_primary_thread_call_with_no_permission_runs_when_an_idle_lists_it(
    before: list[Step], idle: Step, start: float
) -> None:
    steps = [*running(CHILD), (1, "emit_calls", CUSTOM_A), *before, idle, (3, "end_turn", CHILD)]

    trace = run(steps, custom_permissions=False)

    assert trace.started_at == [(start, "a")]


@pytest.mark.parametrize("async_tools", ["enabled", None])
@cases("extra", absent=None, null={"evaluated_permission": None})
def test_custom_call_with_no_permission_runs_only_once_an_idle_lists_it(
    extra: dict[str, Any] | None, async_tools: str | None
) -> None:
    options: dict[str, Any] = {"async_tools": async_tools, "custom_permissions": False}
    steps = emitting(replace(CUSTOM_A, extra=extra))

    unlisted = run(steps, **options)
    listed = run([*steps, (5, "require_action")], **options)

    assert unlisted.yielded == []
    assert listed.started_at == [(5, "a")]


def test_custom_call_that_no_idle_listed_runs_after_the_retries_were_exhausted() -> None:
    trace = run([*running(PRIMARY), (0, "emit_calls", CUSTOM_A), (0, "exhaust_retries")])

    assert [(call.tool_use_id, call.posted) for call in trace.calls] == [("a", True)]


@cases(
    "then",
    running=[(1, "resume")],
    rescheduled=[(1, "reschedule")],
    retries_exhausted=[(1, "exhaust_retries")],
    listed_again=[(1, "reschedule"), (2, "require_action")],
)
def test_listed_call_still_runs_after_the_status_changes(then: list[Step]) -> None:
    steps = [*requiring_action(Call("x", "web_fetch", by_server=True), A_FOR_10S, CUSTOM_B), *then]

    trace = run(steps)

    assert trace.started_at == [(0, "a"), (10, "b")]


def test_listed_call_still_runs_after_another_thread_lists_its_own_calls() -> None:
    listed = [
        *running(CHILD),
        (0, "emit_calls", Call("x", permission="deny"), A_FOR_10S, CUSTOM_B),
        (0, "require_action"),
    ]
    child_idles = [(2, "emit_calls", Call("c", thread=CHILD, permission="ask")), (2, "require_action", CHILD)]

    trace = run([*listed, (1, "resume"), *child_idles])

    assert trace.started_at == [(0, "a"), (10, "b")]


@IN_HISTORY_OR_LIVE
@cases(
    "call",
    denied_with_no_permission_shown=Call("x", "lookup", custom=True, permission="deny"),
    unknown_and_denied_with_no_permission_shown=Call("x", "no_such_tool", custom=True, permission="deny"),
    mcp=Call("x", "lookup", by_server=True, extra=MCP),
)
def test_call_that_needs_no_result_from_a_client_is_neither_run_nor_yielded(call: Call, at: float) -> None:
    trace = run(requiring_action(call, A, at=at), custom_permissions=False)

    assert trace.yielded == ["a"]


@IN_HISTORY_OR_LIVE
@cases(
    "calls, then",
    result=((A_FOR_10S, B), [("send_result", "b"), ("process_input",)]),
    custom_result=((A_FOR_10S, CUSTOM_B), [("send_result", "b"), ("process_input",)]),
    interrupted=((A_FOR_10S, B), [("interrupt",)]),
    no_result_end_turn=((A_FOR_10S, B), [("continue_without_results",), ("end_turn",)]),
    no_result_refusal=((A_FOR_10S, B), [("continue_without_results",), ("end_turn", PRIMARY, "refusal")]),
    no_result_budget_reached=((A_FOR_10S, B), [("continue_without_results",), ("end_turn", PRIMARY, "budget_reached")]),
    no_result_unknown_reason=(
        (A_FOR_10S, B),
        [("continue_without_results",), ("end_turn", PRIMARY, "a_future_reason")],
    ),
    subagent_interrupted_with_all=((CHILD_A_FOR_10S, CHILD_B), [("interrupt",)]),
    subagent_interrupted=((CHILD_A_FOR_10S, CHILD_B), [("interrupt", CHILD)]),
    subagent_terminated=((CHILD_A_FOR_10S, CHILD_B), [("terminate_thread",)]),
    subagent_exhausted_retries=((CHILD_A_FOR_10S, CHILD_B), [("exhaust_retries", CHILD)]),
    subagent_lists_another_call=(
        (CHILD_A_FOR_10S, CHILD_B),
        [("continue_without_results", CHILD), ("emit_calls", Call("c", thread=CHILD)), ("require_action", CHILD)],
    ),
    grader=((Call("a", thread=GRADER, seconds=10), Call("b", thread=GRADER)), [("interrupt",)]),
)
def test_call_that_the_session_no_longer_waits_on_is_neither_run_nor_yielded(
    calls: tuple[Call, ...], then: list[Step], at: float
) -> None:
    steps = [*requiring_action(*calls), *timed(at, then)]

    trace = run(steps)

    assert "b" not in trace.started
    assert "b" not in trace.yielded


@cases(
    "steps",
    pending_result=[*requiring_action(A), (0, "send_result", "a")],
    pending_custom_result=[*requiring_action(CUSTOM_A), (0, "send_result", "a")],
    allowed_after_it_was_resolved=[
        *requiring_action(CHILD_ASK_A),
        (1, "interrupt", CHILD),
        (2, "confirm", "a", "allow"),
        (3, "close_stream"),
    ],
    interrupt_read_with_it=[*in_one_chunk(A), (1, "interrupt")],
    interrupt_read_with_a_custom_call=[*in_one_chunk(CUSTOM_A), (1, "interrupt")],
    end_turn_in_the_history_with_no_idle_that_lists_it=[
        *running(PRIMARY),
        *timed(0, [("emit_calls", CUSTOM_A), ("continue_without_results",), ("end_turn",)]),
    ],
    termination_read_with_it=[*in_one_chunk(A), (1, "terminate")],
)
def test_call_resolved_before_it_starts_is_neither_run_nor_yielded(steps: list[Step]) -> None:
    trace = run(steps)

    assert trace.started == []
    assert trace.yielded == []


@cases(
    "steps, at",
    interrupted=([*requiring_action(A_FOR_10S), (1, "interrupt")], 1),
    another_result=([*requiring_action(A_FOR_10S), (1, "send_result", "a"), (1, "process_input")], 1),
    interrupted_in_the_history_of_a_reconnect=(
        [*requiring_action(A_FOR_10S), (1, "lose", 9), (1, "interrupt"), (2, "close_stream")],
        2.5,
    ),
    subagent_interrupted=([*requiring_action(CHILD_A_FOR_10S), (1, "interrupt", CHILD)], 1),
    subagent_terminated=([*requiring_action(CHILD_A_FOR_10S), (1, "terminate_thread")], 1),
    subagent_lists_only_another_call=(
        [
            *requiring_action(CHILD_A_FOR_10S),
            (1, "continue_without_results", CHILD),
            (1, "emit_calls", CHILD_B),
            (2, "require_action", CHILD),
        ],
        2,
    ),
)
def test_running_tool_is_cancelled_when_the_session_stops_accepting_its_result(steps: list[Step], at: float) -> None:
    trace = run(steps)

    assert trace.tool_ends["a"] == (about(at), "cancelled")


@cases(
    "steps",
    retries_exhausted=[*requiring_action(A_FOR_10S), (1, "exhaust_retries")],
    subagent_retries_exhausted=[*requiring_action(CHILD_A_FOR_10S), (1, "exhaust_retries", CHILD)],
    primary_thread_interrupted=[*requiring_action(CHILD_A_FOR_10S), (1, "interrupt", PRIMARY)],
    early_end_of_the_turn=[*requiring_action(CHILD_A_FOR_10S), (1, "end_turn"), (1, "emit_early_end_turn")],
    listed_by_its_thread=[*running(CHILD), (0, "emit_calls", CHILD_A_FOR_10S), (1, "require_action", CHILD)],
    another_thread_terminated=[*running(CHILD), (0, "emit_calls", A_FOR_10S), (1, "terminate_thread")],
    reconnect=[*requiring_action(A_FOR_10S), (1, "close_stream")],
)
def test_running_tool_finishes_while_the_session_accepts_its_result(steps: list[Step]) -> None:
    trace = run(steps)

    assert trace.tool_ends["a"] == (about(10), "finished")


@pytest.mark.parametrize("async_tools", ["enabled", None])
def test_running_custom_call_is_cancelled_by_an_interrupt_that_comes_before_any_idle(async_tools: str | None) -> None:
    trace = run([*emitting(for_10s(CUSTOM_A)), (2, "interrupt")], async_tools=async_tools)

    assert trace.tool_ends["a"] == (about(2), "cancelled")
    assert [(call.is_error, call.posted) for call in trace.calls] == [(True, True)]


def test_call_runs_when_a_late_idle_that_omits_it_is_read_with_the_idle_that_lists_it() -> None:
    earlier_call = [*running(CHILD), (0, "emit_calls", Call("x", thread=CHILD))]
    late_idle = [
        (1, "reorder"),
        (1, "require_action", CHILD),
        (1, "lose"),
        (1, "continue_without_results", CHILD),
        (1, "emit_calls", CHILD_A),
    ]
    steps = [*earlier_call, (1, "deliver_in_one_chunk"), *late_idle, (1, "require_action", CHILD)]

    trace = run(steps)

    assert trace.texts_sent("a") == ["ran a"]


@cases(
    "fn, posted",
    returned=(once_cancelled(returning("partial")), ([text("partial")], False)),
    raised=(once_cancelled(raising(ToolError("mine"))), ([text(STOPPED)], True)),
    propagated=(cleaning_up_for(0, []), ([text(STOPPED)], True)),
)
def test_cancelled_tool_posts_what_it_returns_or_else_that_it_was_stopped(
    fn: Callable[[Any], Awaitable[Any]], posted: tuple[object, bool]
) -> None:
    trace = run([*requiring_action(A), (1, "interrupt")], tools=[Tool("bash", fn)])

    [call] = trace.calls
    assert (content(call), call.is_error, call.posted) == (*posted, True)


@IN_HISTORY_OR_LIVE
def test_subagents_calls_run_after_an_interrupt_that_names_the_primary_thread(at: float) -> None:
    steps = [*running(CHILD), (0, "emit_calls", CHILD_A_FOR_10S, CHILD_B), (at, "interrupt", PRIMARY)]

    trace = run(steps)

    assert trace.started_at == [(0, "a"), (10, "b")]


@IN_HISTORY_OR_LIVE
def test_subagents_call_runs_when_its_thread_lists_it_again(at: float) -> None:
    steps = [
        (0, "deliver_in_one_chunk"),
        *requiring_action(CHILD_A, at=at),
        (at, "exhaust_retries", CHILD),
        (5, "require_action", CHILD),
    ]

    trace = run(steps)

    assert trace.started_at == [(5, "a")]


@cases(
    "then",
    session_idle=[(0, "require_action", CHILD), (0, "emit_early_end_turn"), (5, "update_session_status")],
    thread_idle=[(0, "emit_early_end_turn"), (0, "start_turn"), (5, "require_action", CHILD)],
)
def test_subagents_call_runs_when_an_idle_lists_it_after_an_early_end_of_the_turn(then: list[Step]) -> None:
    steps = [*running(CHILD), (0, "emit_calls", CHILD_A), (0, "end_turn"), *then]

    trace = run(steps)

    assert trace.started_at == [(5, "a")]


def test_subagents_call_does_not_run_when_an_outdated_session_idle_lists_it_after_an_interrupt() -> None:
    not_listed = [
        *requiring_action(CHILD_A, CHILD_B),
        (0, "emit_calls", Call("c", seconds=1)),
        (0, "require_action"),
        (0, "exhaust_retries", CHILD),
    ]
    listed_again_but_lost = [(0.5, "lose"), (0.5, "require_action", CHILD)]

    trace = run([*not_listed, *listed_again_but_lost, (2, "interrupt")])

    assert trace.started == ["c"]


@cases("idle", listed=[(1, "require_action")], not_listed=[])
@cases(
    "call",
    builtin=ASK_A,
    custom=replace(CUSTOM_A, permission="ask"),
    unknown_permission=Call("a", permission="a_future_permission"),
)
def test_unconfirmed_call_runs_once_it_is_allowed(call: Call, idle: list[Step]) -> None:
    steps = [*emitting(call), *idle, (5, "confirm", "a", "allow"), (5, "process_input")]

    trace = run(steps)

    assert trace.started_at == [(5, "a")]
    assert trace.calls[0].confirmation == "allow"


@pytest.mark.parametrize("result", ["deny", "a_future_result"])
def test_unconfirmed_call_is_yielded_as_denied_unless_it_is_allowed(result: str) -> None:
    steps = [*requiring_action(ASK_A), (5, "confirm", "a", result), (5, "process_input")]

    trace = run(steps)

    assert trace.started == []
    assert trace.yielded_at == [(5, "a")]
    assert trace.calls[0].confirmation == "deny"


@cases(
    "steps, times",
    in_the_history=(requiring_action(ASK_A), 1),
    on_the_stream=(emitting(ASK_A), 1),
    across_a_reconnect=([*requiring_action(ASK_A), (5, "close_stream")], 1),
    already_allowed=([*requiring_action(ASK_A), (0, "confirm", "a", "allow")], 0),
    already_interrupted=([*requiring_action(ASK_A), (0, "interrupt")], 0),
)
def test_unconfirmed_call_is_logged_once(steps: list[Step], times: int, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="anthropic.lib.tools")

    run(steps, until=20)

    assert caplog.messages.count("tool call awaiting confirmation; holding tool=bash tool_use_id=a") == times


@pytest.mark.parametrize("first, second, started", [("allow", "deny", ["a"]), ("deny", "allow", [])])
def test_first_of_two_confirmations_decides_the_call(first: str, second: str, started: list[str]) -> None:
    steps = [*requiring_action(ASK_A), (0, "confirm", "a", first), (0, "confirm", "a", second)]

    trace = run(steps)

    [call] = trace.calls
    assert call.confirmation == first
    assert trace.started == started


DENIED_IN_CHILD: list[Step] = [*requiring_action(CHILD_ASK_A), (0, "confirm", "a", "deny")]
DENY_A_AND_END_THE_TURN: list[Step] = [("confirm", "a", "deny"), ("process_input",), ("end_turn",)]


@cases(
    "steps, confirmation",
    another_clients=(requiring_action(UNOWNED_A), None),
    run_by_the_server=(requiring_action(SERVERS_A, ASK_B), None),
    allowed=([*requiring_action(replace(UNOWNED_A, permission="ask")), (0, "confirm", "a", "allow")], "allow"),
    denied_by_the_user=([*requiring_action(ASK_A), (0, "confirm", "a", "deny")], "deny"),
    denied_by_the_server=(requiring_action(DENY_A, ASK_B), "deny"),
)
def test_call_with_nothing_to_run_is_yielded_with_no_result_and_nothing_is_posted(
    steps: list[Step], confirmation: str | None
) -> None:
    trace = run(steps)

    [call] = trace.calls
    assert (call.result, call.posted, call.is_error, call.confirmation) == (None, False, False, confirmation)
    assert trace.posts == []


@cases(
    "steps, yielded_at",
    by_the_user_in_history=([*requiring_action(ASK_A), *timed(0, DENY_A_AND_END_THE_TURN)], 0),
    by_the_server_in_history=([*requiring_action(DENY_A, B), (0, "interrupt")], 0),
    in_a_subagent_that_ended_its_turn=([*DENIED_IN_CHILD, (0, "process_input", CHILD), (0, "end_turn", CHILD)], 0),
    in_a_terminated_subagent_that_runs_again=(
        [*DENIED_IN_CHILD, (0, "terminate_thread"), (5, "resume_terminated_thread")],
        5,
    ),
    after_another_thread_terminated=(
        [*running(CHILD), (0, "terminate_thread"), (0, "emit_calls", DENY_A), (0, "interrupt")],
        0,
    ),
    during_a_reconnect=([*requiring_action(ASK_A), (5, "close_stream"), *timed(5.2, DENY_A_AND_END_THE_TURN)], 5.5),
    by_a_confirmation_that_the_stream_lost=(
        [*requiring_action(ASK_A), (5, "lose"), *timed(5, DENY_A_AND_END_THE_TURN), (9, "close_stream")],
        9.5,
    ),
)
def test_denied_call_is_yielded_once_although_the_session_no_longer_waits_on_it(
    steps: list[Step], yielded_at: float
) -> None:
    trace = run([*steps, (30, "close_stream")])

    assert trace.yielded_at == [(yielded_at, "a")]
    assert trace.calls[0].confirmation == "deny"


@cases(
    "steps",
    thread_terminated=[*DENIED_IN_CHILD, (0, "terminate_thread")],
    denied_after_its_result=[*requiring_action(ASK_A), (0, "interrupt"), (0, "confirm", "a", "deny")],
    mcp=[*requiring_action(MCP_ASK_A), (1, "confirm", "a", "deny"), (1, "process_input")],
)
def test_denied_call_is_not_yielded_when_its_thread_terminated_its_result_came_first_or_it_is_an_mcp_call(
    steps: list[Step],
) -> None:
    trace = run(steps)

    assert trace.yielded == []


def test_calls_with_nothing_to_run_are_yielded_at_once_while_a_tool_runs() -> None:
    unowned_ask = Call("unowned_ask", "other_clients_tool", permission="ask")
    unowned = Call("unowned", "other_clients_tool")
    denied = Call("denied", "lookup", custom=True, permission="deny")
    steps = [*requiring_action(CHILD_A_FOR_10S), (1, "emit_calls", unowned_ask, unowned, denied), (1, "require_action")]

    trace = run([*steps, (2, "confirm", "unowned_ask", "allow"), (2, "process_input")])

    assert trace.yielded_at == [(1, "unowned"), (1, "denied"), (2, "unowned_ask"), (10, "a")]


def test_another_clients_call_with_no_permission_is_yielded_when_an_idle_lists_it() -> None:
    trace = run([*emitting(APPS_A), (5, "require_action")], custom_permissions=False)

    assert trace.yielded_at == [(5, "a")]


@IN_HISTORY_OR_LIVE
@pytest.mark.parametrize("thread", [PRIMARY, CHILD])
@cases(
    "earlier, answer, started_at",
    allowed=(ASK_A, ("confirm", "a", "allow"), [(5, "a"), (5, "b")]),
    denied=(ASK_A, ("confirm", "a", "deny"), [(5, "b")]),
    unknown_permission=(replace(ASK_A, permission="a_future_one"), ("confirm", "a", "deny"), [(5, "b")]),
)
def test_call_waits_for_the_answer_to_an_earlier_call_of_its_thread(
    earlier: Call, answer: Step, started_at: list[tuple[float, str]], thread: str, at: float
) -> None:
    calls = replace(earlier, thread=thread), replace(B, thread=thread)

    trace = run([*requiring_action(*calls, at=at), (5, *answer), (5, "process_input", thread)])

    assert trace.started_at == started_at


@IN_HISTORY_OR_LIVE
@pytest.mark.parametrize("thread", [PRIMARY, CHILD])
@cases(
    "earlier",
    unconfirmed_call_of_the_server=replace(SERVERS_A, permission="ask"),
    unconfirmed_mcp=MCP_ASK_A,
    built_in_call_of_another_client=UNOWNED_A,
    unconfirmed_call_of_another_client=replace(UNOWNED_A, permission="ask"),
    custom_call_of_another_client=APPS_A,
)
def test_call_does_not_wait_for_a_listed_call_that_the_runner_does_not_run(
    earlier: Call, thread: str, at: float
) -> None:
    calls = replace(earlier, thread=thread), replace(B, thread=thread)

    trace = run(requiring_action(*calls, at=at))

    assert trace.started_at == [(at, "b")]


@pytest.mark.parametrize("thread", [PRIMARY, CHILD])
@cases(
    "calls, input, started",
    web_search=((replace(SERVERS_A, name="web_search"), B), [], ["b"]),
    mcp=((A, Call("b", "lookup", by_server=True, extra=MCP), Call("c")), [], ["a", "c"]),
    confirmed_mcp=((MCP_ASK_A, B), [("confirm", "a", "allow")], ["b"]),
    confirmed_call_of_the_runner=((ASK_A, B), [("confirm", "a", "allow")], ["a", "b"]),
)
def test_turn_ends_when_the_server_writes_its_results_after_those_of_the_runner(
    calls: tuple[Call, ...], input: list[Step], started: list[str], thread: str
) -> None:
    def progress(_session: object) -> list[Step]:
        actions = ("process_input", "write_server_result", "require_action", "end_turn")
        return [*((action, thread) for action in actions), ("end_turn",)]

    emitted = emitting(*(replace(call, thread=thread) for call in calls))
    steps = [*emitted, *timed(5, input), *((at, progress) for at in range(2, 22))]

    trace = run(steps, self_hosted=True, skip_disabled=True)

    assert trace.started == started
    assert trace.ended is not None


@cases(
    "steps, started_at",
    result=([*emitting(ASK_A, B), *timed(5, [("confirm", "a", "deny"), ("lose",), ("process_input",)])], 5),
    reconnect=(
        [
            *emitting(ASK_A, B),
            *timed(5, [("confirm", "a", "deny"), ("lose", 2), ("process_input",)]),
            (7, "close_stream"),
        ],
        7.5,
    ),
    idle_of_a_subagent=(
        [
            *requiring_action(CHILD_ASK_A, CHILD_B),
            *timed(5, [("confirm", "a", "deny"), ("lose",), ("process_input", CHILD)]),
        ],
        5,
    ),
)
def test_call_waits_for_a_sign_that_the_server_answered_an_earlier_call(steps: list[Step], started_at: float) -> None:
    trace = run(steps)

    assert trace.started_at == [(started_at, "b")]


@cases(
    "steps",
    denied=emitting(DENY_A, B),
    later=emitting(B, ASK_A),
    of_another_thread=[*requiring_action(CHILD_ASK_A), (1, "emit_calls", B)],
    of_a_thread_with_no_status_events=emitting(replace(ASK_A, thread=GRADER), replace(B, thread=GRADER)),
    run_by_the_server=emitting(SERVERS_A, B),
    run_by_the_server_and_dropped=[*emitting(SERVERS_A), (1, "continue_without_results"), (1, "emit_calls", B)],
    unlisted_call_of_another_client=emitting(APPS_A, B),
    with_a_result=[*running(CHILD), (0, "emit_calls", ASK_A), (0, "interrupt", PRIMARY), *new_turn_with(B)],
    of_a_turn_that_ended=[
        *requiring_action(ASK_A),
        (0, "continue_without_results"),
        (0, "end_turn"),
        *new_turn_with(B),
    ],
    that_its_thread_stopped_waiting_on=[
        *requiring_action(CHILD_ASK_A),
        (0, "interrupt", CHILD),
        *new_turn_with(CHILD_B),
    ],
)
def test_call_does_not_wait_for_a_call_that_is_not_an_earlier_unanswered_one_of_its_thread(steps: list[Step]) -> None:
    trace = run(steps)

    assert trace.started_at == [(1, "b")]


@cases("order", read_after_the_call=[], read_before_the_call=[(1, "reorder")])
def test_call_runs_once_an_idle_leaves_out_an_earlier_unconfirmed_call(order: list[Step]) -> None:
    dropped = [*requiring_action(ASK_A), (1, "continue_without_results")]

    trace = run([*dropped, *order, (1, "emit_calls", B), (5, "require_action")])

    assert trace.started_at == [(5, "b")]


@cases(
    "before, idle",
    refused=([(1, "emit_calls", REFUSED_A, B)], "require_action"),
    arrives_first=([(1, "reorder"), (1, "emit_calls", REFUSED_A, B)], "require_action"),
    retries_exhausted=([(1, "emit_calls", REFUSED_A, B)], "exhaust_retries"),
)
def test_call_runs_once_an_idle_leaves_out_an_earlier_refused_call(before: list[Step], idle: str) -> None:
    trace = run([(0, "start_turn"), *before, (5, idle)], custom_permissions=False)

    assert trace.started_at == [(5, "b")]


def test_call_waits_for_an_earlier_call_that_waits_for_an_idle_to_list_it() -> None:
    trace = run([*emitting(CUSTOM_A, B), (5, "require_action")], custom_permissions=False)

    assert trace.started_at == [(5, "a"), (5, "b")]


def test_calls_with_nothing_to_run_are_yielded_behind_an_unanswered_call() -> None:
    trace = run(requiring_action(ASK_A, UNOWNED_B, Call("c", permission="deny")))

    assert trace.yielded_at == [(0, "b"), (0, "c")]


def test_call_behind_an_unanswered_call_does_not_keep_the_runner_from_stopping() -> None:
    trace = run([*requiring_action(ASK_A, B), (0, "exhaust_retries")], max_idle=60)

    assert trace.started == []
    assert trace.ended == about(60.5)


ASYNC_WITH_NO_LIMIT: dict[str, Any] = {"async_tools": "enabled", "max_concurrent_calls": None}


def allowing_a(thread: str) -> list[Step]:
    answer = [("confirm", "a", "allow"), ("process_input", thread), ("process_input", thread)]
    calls = replace(ASK_A, thread=thread), Call("b", "read", thread)
    return [*emitting(*calls), (2, "require_action", thread), *timed(5, answer)]


@cases(
    "steps, enabled, otherwise",
    custom_call=(emitting(CUSTOM_A), [(1, "a")], [(1, "a")]),
    call_after_a_custom_call=(emitting(for_10s(CUSTOM_A), B), [(1, "a"), (1, "b")], [(1, "a"), (11, "b")]),
    bash_of_two_threads=(
        [*running(CHILD), (0, "emit_calls", A_FOR_10S), (0, "emit_calls", CHILD_B)],
        [(0, "a"), (0, "b")],
        [(0, "a"), (0, "b")],
    ),
    call_after_an_unconfirmed_call=(allowing_a(PRIMARY), [(1, "b"), (5, "a")], [(5, "a"), (5, "b")]),
    subagents_call_after_an_unconfirmed_call=(allowing_a(CHILD), [(1, "b"), (5, "a")], [(5, "a"), (5, "b")]),
    two_custom_calls=(requiring_action(for_10s(CUSTOM_A), CUSTOM_B), [(0, "a"), (0, "b")], [(0, "a"), (10, "b")]),
    bash_and_a_custom_call=(requiring_action(A_FOR_10S, CUSTOM_B), [(0, "a"), (0, "b")], [(0, "a"), (10, "b")]),
    bash_and_read=(requiring_action(A_FOR_10S, Call("b", "read")), [(0, "a"), (0, "b")], [(0, "a"), (10, "b")]),
    subagents_bash_and_write=(
        requiring_action(CHILD_A_FOR_10S, Call("b", "write", CHILD)),
        [(0, "a"), (0, "b")],
        [(0, "a"), (10, "b")],
    ),
    running_subagents_call_before_an_end_turn=(
        [
            *running(CHILD),
            *timed(0, [("emit_calls", CHILD_A), ("end_turn",), ("emit_early_end_turn",)]),
            (5, "require_action", CHILD),
        ],
        [(5, "a")],
        [(5, "a")],
    ),
)
@pytest.mark.parametrize("async_tools", ["enabled", "disabled", "a_future_type", None])
def test_calls_overlap_and_pass_an_unconfirmed_call_only_with_async_tools(
    steps: list[Step], enabled: list[tuple[float, str]], otherwise: list[tuple[float, str]], async_tools: str | None
) -> None:
    trace = run(steps, async_tools=async_tools, max_concurrent_calls=None, skip_disabled=True)

    assert trace.started_at == (enabled if async_tools == "enabled" else otherwise)


@pytest.mark.parametrize("async_tools", ["enabled", "disabled"])
def test_async_tools_add_no_request(async_tools: str) -> None:
    trace = run(requiring_action(CUSTOM_A), async_tools=async_tools, until=10)

    assert trace.kinds == ["stream", "get", "list", "send"]


@cases(
    "a, b",
    bash_and_bash=(A, B),
    write_and_edit=(Call("a", "write"), Call("b", "edit")),
    subagents_bash_and_bash=(CHILD_A, CHILD_B),
    graders_write_and_bash=(Call("a", "write", GRADER), Call("b", "bash", GRADER)),
)
def test_calls_of_one_tool_or_of_a_grader_run_one_at_a_time_with_async_tools(a: Call, b: Call) -> None:
    trace = run(requiring_action(for_10s(a), b), **ASYNC_WITH_NO_LIMIT)

    assert trace.started_at == [(0, "a"), (10, "b")]


@cases(
    "limit, started_at",
    default=({}, [(0, "a"), (10, "b"), (20, "c")]),
    two=({"max_concurrent_calls": 2}, [(0, "a"), (0, "b"), (10, "c")]),
)
def test_calls_start_oldest_first_within_the_limit_with_async_tools(
    limit: dict[str, Any], started_at: list[tuple[float, str]]
) -> None:
    calls = [replace(CUSTOM_A, id=id, seconds=10) for id in "abc"]

    trace = run(requiring_action(*calls), async_tools="enabled", **limit)

    assert trace.started_at == started_at


def test_call_does_not_wait_for_an_earlier_call_of_a_busy_tool_with_async_tools() -> None:
    trace = run(emitting(A_FOR_10S, B, Call("c", "read")), **ASYNC_WITH_NO_LIMIT)

    assert trace.started_at == [(1, "a"), (1, "c"), (11, "b")]


@pytest.mark.parametrize("permission, started_at", [("allow", [(1, "a")]), ("ask", []), ("deny", [])])
def test_custom_call_follows_its_permission_before_any_idle_with_async_tools(
    permission: str, started_at: list[tuple[float, str]]
) -> None:
    trace = run(emitting(replace(CUSTOM_A, permission=permission)), **ASYNC_WITH_NO_LIMIT)

    assert trace.started_at == started_at


@cases(
    "a, result",
    user_custom_tool_result=(CUSTOM_A, "user.custom_tool_result"),
    agent_tool_result_for_a_custom_call=(CUSTOM_A, "agent.tool_result"),
    agent_tool_result=(A, "agent.tool_result"),
)
def test_only_the_call_that_the_server_closes_is_cancelled(a: Call, result: str) -> None:
    steps = [*requiring_action(for_10s(a), for_10s(CUSTOM_B)), (2, "resume"), (2, "close_call", "a", result)]

    trace = run(steps, **ASYNC_WITH_NO_LIMIT)

    assert trace.tool_ends == {"a": (about(2), "cancelled"), "b": (about(10), "finished")}


CLOSED_SUBAGENT_CALL = cases(
    "closed, result",
    custom=(CHILD_CUSTOM_A, "user.custom_tool_result"),
    builtin=(CHILD_A, "agent.tool_result"),
)


@CLOSED_SUBAGENT_CALL
def test_running_subagent_call_that_the_server_closes_is_cancelled_and_posted_as_stopped(
    closed: Call, result: str
) -> None:
    calls = for_10s(closed), Call("b", "read", CHILD, seconds=10)

    trace = run([*emitting(*calls), (2, "close_call", "a", result)], **ASYNC_WITH_NO_LIMIT)

    assert trace.tool_ends == {"a": (about(2), "cancelled"), "b": (about(11), "finished")}
    assert trace.texts_sent("a") == [STOPPED.replace("bash", closed.name)]
    assert (trace.calls[0].tool_use_id, trace.calls[0].posted) == ("a", True)


@CLOSED_SUBAGENT_CALL
@cases("before, after", on_the_stream=([], []), after_a_reconnect=([(2, "lose")], [(3, "close_stream")]))
def test_queued_subagent_call_that_the_server_closes_is_neither_run_nor_yielded(
    closed: Call, result: str, before: list[Step], after: list[Step]
) -> None:
    steps = [*emitting(for_10s(CHILD_B), closed), *before, (2, "close_call", "a", result), *after]

    trace = run(steps, async_tools="enabled")

    assert trace.started == ["b"]
    assert trace.yielded == ["b"]


def test_interrupt_cancels_every_running_call_with_async_tools() -> None:
    calls = A_FOR_10S, for_10s(CUSTOM_B), replace(CUSTOM_A, id="c", seconds=10)

    trace = run([*requiring_action(*calls), (2, "interrupt")], **ASYNC_WITH_NO_LIMIT)

    assert trace.tool_ends == {id: (about(2), "cancelled") for id in "abc"}


@cases(
    "calls, then",
    closed_by_the_server=((A_FOR_10S, B), [("close_call", "b", "agent.tool_result")]),
    subagent_idles_without_it=(
        (CHILD_A_FOR_10S, CHILD_B),
        [("lose",), ("close_call", "b", "agent.tool_result"), ("require_action", CHILD)],
    ),
    subagent_terminated=((CHILD_A_FOR_10S, CHILD_B), [("terminate_thread",)]),
    grader_interrupted=((Call("a", thread=GRADER, seconds=10), Call("b", thread=GRADER)), [("interrupt",)]),
)
def test_queued_call_that_was_resolved_does_not_run_with_async_tools(calls: tuple[Call, ...], then: list[Step]) -> None:
    trace = run([*emitting(*calls), *timed(2, then)], **ASYNC_WITH_NO_LIMIT)

    assert trace.started == ["a"]


NOT_CONTENT = "tool 'bash' returned neither a string nor content blocks"
NOT_JSON_BLOCK: Any = {"type": "a_future_block", "value": object()}


@cases(
    "returned, posted",
    string=("hello", [text("hello")]),
    none=(None, [text("(no output)")]),
    empty_string=("", [text("(no output)")]),
    whitespace=(" \n", [text(" \n")]),
    no_blocks=([], [text("(no output)")]),
    empty_text_and_image=([text(""), IMAGE], [text("(no output)"), IMAGE]),
    text_with_other_fields=([{**text(" "), "cache_control": {"type": "ephemeral"}}], [text(" ")]),
    document=([{"type": "document", "title": "doc"}], [{"type": "document", "title": "doc"}]),
    search_result=(
        [{"type": "search_result", "title": "hit"}],
        [{"type": "search_result", "title": "hit", "citations": {"enabled": False}}],
    ),
    search_result_with_citations=(
        [{"type": "search_result", "citations": {"enabled": True}}],
        [{"type": "search_result", "citations": {"enabled": True}}],
    ),
    block_that_a_session_does_not_take=(
        [{"type": "tool_reference", "tool_name": "météo"}],
        [text('{"type": "tool_reference", "tool_name": "m\\u00e9t\\u00e9o"}')],
    ),
    block_with_no_type=([{"rows": 1}], [text('{"rows": 1}')]),
    text_block_with_no_text=([{"type": "text"}], [text("(no output)")]),
    text_that_is_not_a_string=([text(5)], [text(5)]),
    lone_surrogate=("a\ud800", [text("a�")]),
)
def test_tool_output_is_posted_as_session_content(returned: object, posted: object) -> None:
    trace = run(requiring_action(A), tools=[Tool("bash", returning(returned))])

    [call] = trace.calls
    assert (call.is_error, call.posted) == (False, True)
    assert content(call) == posted


@cases(
    "fn, message",
    returns_a_dict=(returning(text("not in a list")), NOT_CONTENT),
    returns_a_list_of_strings=(returning(["a"]), NOT_CONTENT),
    returns_a_list_of_none=(returning([None]), NOT_CONTENT),
    returns_a_block_that_is_not_json=(returning([NOT_JSON_BLOCK]), NOT_CONTENT),
    returns_a_number=(returning(5), "TypeError(\"'int' object is not iterable\")"),
    unexpected_error=(raising(RuntimeError("nope")), "RuntimeError('nope')"),
    tool_error=(raising(ToolError([{"type": "text", "text": "mine"}])), "mine"),
    tool_error_with_a_block_that_is_not_json=(raising(ToolError([NOT_JSON_BLOCK])), NOT_CONTENT),
    timeout_error=(raising(TimeoutError("its own")), "TimeoutError('its own')"),
)
def test_tool_that_fails_posts_an_error_result(fn: Callable[[Any], Awaitable[Any]], message: str) -> None:
    trace = run(requiring_action(A), tools=[Tool("bash", fn)])

    [call] = trace.calls
    assert (call.is_error, call.posted) == (True, True)
    assert content(call) == [text(message)]


@cases("error, tracebacks", unexpected_error=(RuntimeError(), 1), tool_error=(ToolError("mine"), 0))
def test_only_an_unexpected_tool_error_is_logged_with_its_traceback(
    error: Exception, tracebacks: int, caplog: pytest.LogCaptureFixture
) -> None:
    run(requiring_action(A), tools=[Tool("bash", raising(error))])

    assert caplog.text.count("Traceback") == tracebacks


def test_tool_gets_a_shallow_copy_of_the_events_input() -> None:
    async def clear(input: dict[str, Any]) -> None:
        input.pop("nested").clear()

    trace = run(requiring_action(Call("a", "bash", extra={"input": {"nested": {"x": 1}}})), tools=[Tool("bash", clear)])

    assert trace.calls[0].event.input == {"nested": {}}


def test_last_of_two_tools_with_one_name_runs() -> None:
    tools = [Tool("bash", returning("first")), Tool("bash", returning("last"))]

    trace = run(requiring_action(A), tools=tools)

    assert content(trace.calls[0]) == [text("last")]


@ON_A_REAL_CLOCK
def test_sync_tool_runs_off_the_event_loop(backend: str) -> None:
    def blocking(_input: object) -> str:
        loop_ran = threading.Event()
        anyio.from_thread.run_sync(loop_ran.set)
        return str(loop_ran.wait(5))

    steps = [*requiring_action(A), (0, "exhaust_retries")]

    trace = run(steps, backend=backend, tools=[SyncTool("bash", blocking)], max_idle=0, until=30)

    assert content(trace.calls[0]) == [text("True")]


def test_tool_that_runs_too_long_times_out_with_an_error_result() -> None:
    trace = run(requiring_action(Call("a", "bash", seconds=500)))

    assert trace.yielded_at == [(325, "a")]
    assert trace.calls[0].is_error
    assert content(trace.calls[0]) == [text(TIMED_OUT)]


@pytest.mark.parametrize("outcome", [returning("partial"), raising(ToolError("mine"))], ids=["returned", "raised"])
def test_tool_that_handles_its_timeout_still_times_out(outcome: Callable[[Any], Awaitable[Any]]) -> None:
    trace = run(requiring_action(A), tools=[Tool("bash", once_cancelled(outcome))])

    assert (content(trace.calls[0]), trace.calls[0].is_error) == ([text(TIMED_OUT)], True)


@cases("interrupted, cleanup, sent", before=(323, 10, STOPPED), after=(327, 4, TIMED_OUT))
def test_tool_times_out_unless_it_was_cancelled_before_325_seconds(interrupted: int, cleanup: int, sent: str) -> None:
    trace = run([*requiring_action(A), (interrupted, "interrupt")], tools=[Tool("bash", cleaning_up_for(cleanup, []))])

    assert trace.texts_sent("a") == [sent]


def test_tool_is_not_timed_out_before_the_bash_tools_own_timeout() -> None:
    trace = run(requiring_action(Call("a", seconds=BASH_DEFAULT_TIMEOUT)))

    assert not trace.calls[0].is_error


@cases("then, sent", interrupted=([(1, "interrupt")], STOPPED), timed_out=([], TIMED_OUT))
def test_blocked_sync_tool_is_abandoned_at_its_timeout(
    then: list[Step], sent: str, request: pytest.FixtureRequest
) -> None:
    release = threading.Event()
    request.addfinalizer(release.set)

    trace = run([*requiring_action(A), *then], tools=[SyncTool("bash", lambda _: str(release.wait(5)))])

    assert trace.yielded_at == [(325, "a")]
    assert trace.texts_sent("a") == [sent]


@cases(
    "then, at",
    terminated=([(1, "terminate")], 151),
    cancelled=([(1, "cancel_consumer")], 151),
    interrupted_earlier=([(1, "interrupt"), (100, "cancel_consumer")], 250),
    near_its_timeout=([(300, "cancel_consumer")], 325),
)
def test_blocked_sync_tool_is_abandoned_at_most_150_seconds_after_the_runner_stops(
    then: list[Step], at: float, request: pytest.FixtureRequest
) -> None:
    release = threading.Event()
    request.addfinalizer(release.set)

    trace = run([*requiring_action(A), *then], tools=[SyncTool("bash", lambda _: str(release.wait(5)))])

    assert trace.times("send")[0] == about(at)
    assert trace.texts_sent("a")[0] == STOPPED


@ON_A_REAL_CLOCK
@pytest.mark.filterwarnings("ignore:Async generator:ResourceWarning")  # trio's, for a stream that is left early
@pytest.mark.parametrize("ending", ["interrupt", "terminate", "cancel_consumer"])
def test_cancelled_sync_tool_is_awaited_until_it_returns(ending: str, backend: str) -> None:
    def blocking(_: object) -> str:
        time.sleep(0.5)
        return "finished"

    tool = SyncTool("bash", blocking)
    steps = [*requiring_action(A), once_started(tool), *timed(0.2, [(ending,), posted("a"), ("cancel_consumer",)])]

    trace = run(steps, backend=backend, tools=[tool], until=30)

    assert trace.texts_sent("a")[0] == "finished"


def test_result_of_a_call_whose_thread_terminated_is_not_posted() -> None:
    trace = run([*requiring_action(CHILD_A_FOR_10S), (1, "terminate_thread")])

    assert trace.posts == []
    assert (content(trace.calls[0]), trace.calls[0].posted) == ([text(STOPPED)], False)


def test_call_does_not_start_until_its_terminated_thread_is_read_as_running() -> None:
    resumed_unseen = [(1, "lose"), (1, "resume_terminated_thread"), (1, "emit_calls", CHILD_A)]
    steps = [*running(CHILD), (0, "terminate_thread"), *resumed_unseen, (5, "close_stream")]

    trace = run(steps, until=10)

    assert trace.times("send") == about([5.5])
    assert trace.calls[0].posted


@cases(
    "jitter, attempts",
    longest_jitter=(1, [0, 1, 3, 7, 15, 31, 61, 91]),
    shortest_jitter=(0, [0, 0.5, 1.5, 3.5, 7.5, 15.5, 30.5, 45.5]),
)
@pytest.mark.parametrize("status", [408, 409, 429, 500, 503, "reset"])
def test_failed_post_is_retried_with_backoff(status: int | str, jitter: float, attempts: list[float]) -> None:
    steps = [*requiring_action(A), (0, "fail", "send", status, 7)]

    trace = run(steps, jitter=jitter)

    assert trace.times("send") == about(attempts)
    assert trace.calls[0].posted


def test_send_attempts_get_longer_limits() -> None:
    steps = [*requiring_action(A), (0, "fail", "send", "hang", 6)]

    trace = run(steps, until=1000)

    limits_and_backoffs = [15 + 1, 30 + 2, 60 + 4, 120 + 8, 240 + 16, 240 + 30]
    assert trace.times("send") == about([0, *itertools.accumulate(limits_and_backoffs)])
    assert trace.calls[0].posted


def test_failed_post_is_retried_past_the_retry_window_while_the_runner_is_attached() -> None:
    enough_to_overflow_the_backoff = 1100
    steps = [*requiring_action(A), (0, "fail", "send", 503, enough_to_overflow_the_backoff)]

    trace = run(steps, until=40_000)

    assert trace.calls[0].posted


@pytest.mark.parametrize("status", [401, 403, 404, 422])
def test_post_refused_for_another_reason_is_not_repeated_and_the_next_call_runs(status: int) -> None:
    steps = [*requiring_action(A, B), (0, "fail", "send", status)]

    trace = run(steps)

    assert trace.statuses("send") == [status, 200]
    assert [(call.tool_use_id, call.posted) for call in trace.calls] == [("a", False), ("b", True)]


@cases(
    "call, message",
    invalid_content=(
        Call("a", "bash", output="error_image"),
        "The API refused the result of tool 'bash': 400 Invalid content (path: /v1/sessions/sesn_1/events, type: error)",
    ),
    too_large=(
        Call("a", "lookup", custom=True, output="huge"),
        "The API refused the result of tool 'lookup': 413 Request is too large (path: /v1/sessions/sesn_1/events, type: error)",
    ),
)
def test_refused_result_is_replaced_with_an_error_result(call: Call, message: str) -> None:
    trace = run(requiring_action(call))

    refused, accepted = trace.posts
    assert accepted.events == [{**refused.events[0], "is_error": True, "content": [text(message)]}]
    [dispatched] = trace.calls
    assert (dispatched.result, dispatched.is_error, dispatched.posted) == (accepted.events[0], True, True)


@cases(
    "body, message",
    text=("Too large", "413 Too large (path: /v1/sessions/sesn_1/events)"),
    other_json=('{"message":"Too large"}', '413 {"message":"Too large"} (path: /v1/sessions/sesn_1/events)'),
    empty=("", "413 status code (no body) (path: /v1/sessions/sesn_1/events)"),
    details=(
        '{"error":{"type":"request_too_large","message":"Too large","details":{"error_code":"example","limit":5}}}',
        "413 Too large (error_code: example, path: /v1/sessions/sesn_1/events, type: request_too_large)"
        '\n\n{\n  "error_code": "example",\n  "limit": 5\n}',
    ),
)
def test_error_result_has_the_message_of_the_refusal(monkeypatch: pytest.MonkeyPatch, body: str, message: str) -> None:
    def with_body(status: int, _message: str) -> httpx2.Response:
        return httpx2.Response(status, text=body)

    monkeypatch.setattr(_fake_sessions_api, "error", with_body)

    trace = run([*requiring_action(A), (0, "fail", "send", 413)])

    assert trace.texts_sent("a")[-1] == f"The API refused the result of tool 'bash': {message}"


def test_error_result_is_sent_at_once_and_retried_with_the_backoff_of_a_second_failure() -> None:
    steps = [*requiring_action(A), (0, "fail", "send", 400), (0, "fail", "send", 503)]

    trace = run(steps)

    _, failed, accepted = trace.posts
    assert accepted.events == failed.events
    assert trace.times("send") == about([0, 0, 2])


def test_original_result_is_yielded_when_the_error_result_is_refused_too() -> None:
    steps = [*requiring_action(A), (0, "fail", "send", 400, 2)]

    trace = run(steps)

    original, _ = trace.posts
    [call] = trace.calls
    assert (call.result, call.is_error, call.posted) == (original.events[0], False, False)


@pytest.mark.parametrize(
    "stop, stop_at, last_attempt, exited",
    [
        param("terminate", 5, 300, 300, id="stopped_inside_the_window"),
        param("terminate", 400, 391, 400, id="stopped_after_the_window"),
        param("cancel_consumer", 400, 391, 400, id="cancelled_after_the_window"),
    ],
)
def test_stopping_runner_stops_retrying_a_post_when_the_retry_window_has_passed(
    stop: str, stop_at: float, last_attempt: float, exited: float
) -> None:
    steps = [*requiring_action(A), (0, "fail", "send", 503, 100), (stop_at, stop)]

    trace = run(steps)

    assert trace.times("send")[-1] == about(last_attempt)
    assert trace.exited == about(exited)


def test_call_whose_post_failed_for_the_whole_retry_window_is_yielded_as_not_posted() -> None:
    steps = [*requiring_action(A), (0, "fail", "send", 503, 100), (5, "terminate")]

    trace = run(steps)

    assert trace.yielded_at == [(300, "a")]
    assert not trace.calls[0].posted


@cases(
    "steps",
    during_a_backoff=[(0, "fail", "send", 503, 100)],
    during_a_request=[(0, "fail", "send", "hang", 100)],
    after_the_session_ended=[(0, "fail", "send", 503, 100), (5, "terminate")],
)
def test_cancelled_consumer_waits_30_seconds_for_a_failing_post(
    steps: list[Step], caplog: pytest.LogCaptureFixture
) -> None:
    trace = run([*requiring_action(A), *steps, (10, "cancel_consumer")])

    assert trace.exited == about(40)
    assert trace.times("send")[-1] <= 40
    assert "drain timeout exceeded" in caplog.text


@pytest.mark.parametrize("failures, exited", [(0, 50), (100, 80)])
def test_post_gets_30_seconds_after_a_tool_that_returned_late_to_a_cancelled_consumer(
    failures: int, exited: float
) -> None:
    steps = [*requiring_action(A), (0, "fail", "send", 503, failures), (10, "cancel_consumer")]

    trace = run(steps, tools=[Tool("bash", cleaning_up_for(40, []))])

    assert trace.times("send")[0] == about(50)
    assert trace.exited == about(exited)


def test_consumer_that_closes_the_iterator_waits_30_seconds_for_a_failing_post() -> None:
    steps = [*requiring_action(CHILD_A_FOR_10S), (0, "fail", "send", 503, 100), (5, "emit_calls", UNOWNED_B)]

    trace = run(steps, consumer=stop_at_the_first_call)

    assert trace.exited == about(35)


def test_error_result_shares_the_retry_window_of_the_refused_result() -> None:
    faults = [(0, "fail", "send", 503, 3), (0, "fail", "send", 400), (0, "fail", "send", 503, 100)]
    steps = [*requiring_action(A), *faults, (0.5, "terminate")]

    trace = run(steps)

    assert trace.exited == about(300)


def test_retry_window_starts_at_the_first_attempt_and_its_last_attempt_can_be_replaced() -> None:
    faults = [(0, "fail", "send", 503, 14), (0, "fail", "send", 400)]
    steps = [*requiring_action(A), *faults, (7, "terminate")]

    trace = run(steps, latency=2)

    assert trace.times("send") == about([6, 9, 13, 19, 29, *range(47, 304, 32), 306, 308])


def test_connects_by_opening_the_stream_then_reading_the_session_and_the_history() -> None:
    trace = run(requiring_action(A), page_size=4, until=10)

    assert trace.kinds == ["stream", "get", "list", "list", "send"]


HISTORY_EVENT_TYPES = [
    *("agent.tool_use", "agent.custom_tool_use", "agent.tool_result"),
    *("user.tool_result", "user.custom_tool_result", "user.tool_confirmation"),
    *(f"session.status_{status}" for status in ("idle", "running", "rescheduled", "terminated")),
    *(f"session.thread_status_{status}" for status in ("running", "rescheduled", "idle", "terminated")),
]


def test_history_is_asked_for_in_pages_of_1000_tool_and_status_events() -> None:
    trace = run(ENDED_TURN, page_size=2, until=10)

    _stream, _get, first_page, second_page = trace.requests
    query = [("limit", "1000"), *(("types[]", type) for type in HISTORY_EVENT_TYPES)]
    assert first_page.http.url.params.multi_items() == query
    assert second_page.http.url.params.multi_items() == [*query, ("page", "2")]


@pytest.mark.parametrize(
    "kind, retry_counts",
    [
        ("stream", ["0", "1", "0", "0", "0"]),
        ("get", ["0", "0", "1", "0", "0"]),
        ("list", ["0", "0", "0", "1", "0"]),
        ("send", ["0", "0", "0", "0", "1"]),
    ],
)
def test_request_is_retried_as_the_client_is_configured_to(kind: str, retry_counts: list[str]) -> None:
    steps = [*requiring_action(A), (0, "fail", kind, 503)]

    trace = run(steps, client_options={"max_retries": 1}, until=10)

    assert trace.headers("x-stainless-retry-count") == retry_counts


@cases(
    "jitter, attempts",
    longest_jitter=(1, [0, 0.5, 1.5, 3.5, 7.5, 15.5, 25.5, 35.5]),
    shortest_jitter=(0, [0, 0.25, 0.75, 1.75, 3.75, 7.75, 12.75, 17.75]),
)
@pytest.mark.parametrize("kind", ["stream", "list", "get"])
@pytest.mark.parametrize("status", [429, 500, "reset"])
def test_failed_connection_is_retried_with_backoff_before_anything_runs(
    kind: str, status: int | str, jitter: float, attempts: list[float]
) -> None:
    steps = [(0, "fail", kind, status, 7), *requiring_action(A, at=1)]

    trace = run(steps, until=100, jitter=jitter)

    assert trace.times("stream") == about(attempts)
    assert trace.starts == [(about(attempts[-1]), "a")]


def test_stream_of_a_failed_connection_is_closed_before_the_backoff() -> None:
    trace = run([(0, "fail", "get", 503)], until=10)

    assert trace.times("stream") == about([0, 0.5])
    assert trace.closes[0] == about(0)


@pytest.mark.parametrize("how", ["eof", "error", "reset"])
def test_backoff_starts_over_when_the_stream_delivers_an_event(how: str) -> None:
    steps = [(1, "close_stream", how), (2, "close_stream", how), (4, "start_turn"), (5, "close_stream", how)]

    trace = run(steps, until=10)

    assert trace.times("stream") == about([0, 1.5, 3, 5.5])


def test_backoff_starts_over_when_the_stream_delivers_an_event_that_the_history_had() -> None:
    steps = [(0, "fail", "stream", 503, 2), (7.6, "start_turn"), (20, "close_stream")]

    trace = run(steps, until=25, latency=2)

    assert trace.times("stream") == about([0, 2.5, 5.5, 20.5])


def test_nothing_runs_from_a_partly_read_history() -> None:
    second_page_fails = [(0, "fail", "list", None), (0, "fail", "list", 500)]

    trace = run([*requiring_action(A), (0, "interrupt"), *second_page_fails], page_size=4)

    assert trace.started == []


@pytest.mark.parametrize("failing", ["stream", "get", "list"])
@pytest.mark.parametrize("interrupted, started", [(True, ["a"]), (False, ["a", "b"])])
def test_no_call_starts_while_disconnected(failing: str, interrupted: bool, started: list[str]) -> None:
    disconnected = [(5, "fail", failing, 503, 18), (5, "close_stream", "reset")]
    steps = [*requiring_action(A_FOR_10S, B), *disconnected, *[(6, "interrupt")] * interrupted]

    trace = run(steps, until=200)

    assert trace.started == started
    assert all(at == about(0) or at > 20 for at, _ in trace.started_at)


def test_call_that_finishes_during_a_history_read_is_not_followed_by_a_call_from_its_first_pages() -> None:
    steps = [*requiring_action(A_FOR_10S, B), (7, "interrupt"), (10, "close_stream")]

    trace = run(steps, latency=1, page_size=3)

    assert trace.started == ["a"]


@pytest.mark.parametrize("kind", ["get", "list"])
@pytest.mark.parametrize("body", ["html", "half_json"])
def test_read_whose_body_is_not_from_the_api_reconnects(kind: str, body: str) -> None:
    steps = [*requiring_action(A_FOR_10S), (1, "fail", kind, body), (1, "close_stream")]

    trace = run(steps, until=20)

    assert trace.kinds.count("stream") == 3
    assert trace.texts_sent("a") == ["ran a"]


def test_error_that_is_not_an_api_failure_is_raised_by_the_first_read() -> None:
    def without_id(client: AsyncAnthropic, _session_id: str, **options: Any) -> SessionToolRunner:
        return SessionToolRunner(client, "", **options)

    with pytest.RaisesGroup(pytest.RaisesGroup(ValueError)):
        run([], runner=without_id)


@pytest.mark.parametrize("kind", ["stream", "get", "list"])
def test_reads_get_longer_limits_until_a_connection_succeeds(kind: str) -> None:
    steps = [(0, "fail", kind, "hang", 6), (800, "fail", kind, "hang"), (800, "close_stream")]

    trace = run(steps, until=900, max_idle=None)

    limits_and_backoffs = [15 + 0.5, 30 + 1, 60 + 2, 120 + 4, 240 + 8, 240 + 10]
    after_it_succeeded = [800 + 10, 800 + 10 + 15 + 10]
    assert trace.times(kind) == about([0, *itertools.accumulate(limits_and_backoffs), *after_it_succeeded])


@pytest.mark.parametrize(
    "kind, requests", [("stream", ["stream"]), ("get", ["stream", "get"]), ("list", ["stream", "get", "list"])]
)
@pytest.mark.parametrize("status", [400, 401, 403, 404, 422])
def test_read_refused_permanently_is_raised(kind: str, requests: list[str], status: int) -> None:
    steps = [*requiring_action(A), (0, "fail", kind, status)]

    trace = run(steps)

    assert trace.error is not None and trace.error.status_code == status
    assert trace.ended == about(0)
    assert trace.kinds == requests


def test_refused_read_is_raised_after_the_running_call_is_yielded_and_the_tools_are_closed() -> None:
    seen: list[str] = []

    async def consumer(calls: AsyncIterable[DispatchedToolCall]) -> None:
        async for _ in calls:
            seen.append("yielded")

    tool = Tool("bash", cleaning_up_for(5, seen), close=lambda: seen.append("closed"))
    steps = [*requiring_action(A), (1, "fail", "stream", 403), (1, "close_stream")]

    trace = run(steps, tools=[tool], consumer=consumer)

    assert seen == ["cleaned up", "yielded", "closed"]
    assert trace.error is not None


def test_refused_read_is_not_raised_to_a_consumer_that_closes_the_iterator() -> None:
    steps = [*requiring_action(A_FOR_10S), (1, "fail", "stream", 403), (1, "close_stream")]

    trace = run(steps, consumer=stop_at_the_first_call)

    assert trace.error is None


UNPOSTABLE = [{"type": "image", "source": object()}]


@cases(
    "steps, output, error, order",
    reading=([(1, "close_stream", "bug")], "ok", AnthropicError, ["closed"]),
    reading_while_a_call_runs=(
        [*requiring_action(A), (1, "close_stream", "bug")],
        "ok",
        AnthropicError,
        ["ran", "closed"],
    ),
    posting=(requiring_action(A), UNPOSTABLE, TypeError, ["ran", "closed"]),
    posting_once_stopping=([*requiring_action(A), (1, "terminate")], UNPOSTABLE, TypeError, ["ran", "closed"]),
)
def test_exception_that_is_not_an_api_failure_interrupts_iteration_and_propagates_after_cleanup(
    steps: list[Step], output: object, error: type[Exception], order: list[str]
) -> None:
    seen: list[str] = []

    async def slow(_input: object) -> object:
        with anyio.CancelScope(shield=True):
            await anyio.sleep(10)
        seen.append("ran")
        return output

    async def consumer(calls: AsyncIterable[DispatchedToolCall]) -> None:
        async for _ in calls:
            seen.append("yielded")
        seen.append("ended")

    tool = Tool("bash", slow, close=lambda: seen.append("closed"))
    group_of_the_runner = pytest.RaisesGroup(error)

    with pytest.RaisesGroup(group_of_the_runner):
        run(steps, tools=[tool], consumer=consumer)

    assert seen == order


def test_call_that_the_stream_lost_runs_after_the_next_reconnect() -> None:
    steps = [(0, "start_turn"), (1, "lose"), (1, "emit_calls", A), (2, "require_action"), (30, "close_stream")]

    trace = run(steps)

    assert trace.started_at == [(30.5, "a")]


@pytest.mark.parametrize(
    "call",
    [param(A, id="ran"), param(UNOWNED_A, id="another_clients"), param(DENY_A, id="denied")],
)
def test_handled_call_is_not_handled_again_after_a_reconnect(call: Call) -> None:
    unconfirmed = Call("x", permission="ask")
    steps = [*requiring_action(call, unconfirmed), (0, "fail", "send", 403), (5, "close_stream")]

    trace = run(steps)

    assert trace.yielded == ["a"]


def test_repeated_events_neither_run_a_resolved_call_nor_change_the_status() -> None:
    child_requires_action = [(1, "start_turn", CHILD), (2, "emit_calls", CHILD_B), (2, "require_action", CHILD)]
    repeats = [(9, "duplicate", 9), (9, "close_stream", "reset")]
    steps = [
        *requiring_action(A_FOR_10S),
        (1, "continue_without_results"),
        *child_requires_action,
        (3, "interrupt"),
        *repeats,
    ]

    trace = run(steps, latency=0.5, max_idle=60)

    assert trace.started == ["a"]
    assert trace.ended == about(74.5)


@pytest.mark.parametrize("result", ["allow", "deny"])
def test_confirmation_that_arrives_before_its_call_decides_it(result: str) -> None:
    confirmed = [("reorder",), ("emit_calls", ASK_A), ("confirm", "a", result), ("process_input",)]

    trace = run([(0, "start_turn"), *timed(1, confirmed)])

    assert trace.yielded_at == [(1, "a")]
    assert trace.calls[0].confirmation == result


def test_calls_that_an_idle_lists_before_they_arrive_run_in_the_order_of_their_events() -> None:
    running_call = requiring_action(Call("c", thread=CHILD, seconds=10))
    steps = [*running_call, (1, "reorder"), (1, "emit_calls", A, B), (2, "require_action")]

    trace = run(steps)

    assert trace.started == ["c", "a", "b"]


def test_call_with_nothing_to_run_is_yielded_when_the_event_that_resolves_it_is_read_with_it() -> None:
    trace = run([*in_one_chunk(UNOWNED_A), (1, "interrupt")])

    assert trace.yielded == ["a"]


@cases(
    "end, ended",
    terminated=((1, "terminate"), 1),
    archived=((1, "archive"), 1),
    deleted=((1, "delete"), 1),
    archived_with_no_event_until_the_inactive_stream_closes=((1, "archive", False), 600.5),
)
def test_iteration_ends_with_no_error_when_the_session_ends(end: Step, ended: float) -> None:
    trace = run([*requiring_action(ASK_A), end], max_idle=None)

    assert trace.ended == about(ended)
    assert trace.error is None


def test_not_found_is_raised_when_the_session_is_deleted_with_no_event() -> None:
    trace = run([*requiring_action(ASK_A), (1, "delete", False)], max_idle=None)

    assert trace.ended == about(600.5)
    assert isinstance(trace.error, NotFoundError)


@pytest.mark.parametrize(
    "end, requests",
    [("terminate", ["stream", "get", "list"]), ("archive", ["stream", "get", "list"]), ("delete", ["stream"])],
)
def test_nothing_runs_and_iteration_ends_after_one_connection_to_an_ended_session(
    end: str, requests: list[str]
) -> None:
    trace = run([*requiring_action(A, UNOWNED_B, Call("c", permission="deny")), (0, end)])

    assert trace.ended == about(0)
    assert trace.kinds == requests
    assert trace.started == []
    assert trace.yielded == []


def test_nothing_runs_when_the_session_ends_between_the_reads_of_a_connection() -> None:
    steps = [*requiring_action(A), (4, "lose", 2), (4, "terminate")]

    trace = run(steps, latency=2)

    assert trace.started == []
    assert trace.ended == about(6)


@cases(
    "stop, at, yielded",
    session_ended=([(1, "archive")], 1, ["a"]),
    read_refused=([(1, "fail", "stream", 401), (1, "close_stream")], 1.5, ["a"]),
    consumer_cancelled=([(1, "cancel_consumer")], 1, []),
)
def test_running_tool_is_cancelled_and_posted_and_queued_calls_never_start_once_stopping(
    stop: list[Step], at: float, yielded: list[str]
) -> None:
    trace = run([*requiring_action(A_FOR_10S, B), *stop])

    assert trace.started == ["a"]
    assert trace.texts_sent("a")[0] == STOPPED
    assert trace.exited == about(at)
    assert trace.yielded == yielded


def test_only_the_running_call_is_yielded_once_a_reconnect_reads_that_the_session_ended() -> None:
    lost_call = [(1, "lose", 9), (1, "emit_calls", UNOWNED_B), (1, "require_action")]
    steps = [*requiring_action(CHILD_A_FOR_10S), *lost_call, (2, "archive", False), (2, "close_stream")]

    trace = run(steps)

    assert trace.yielded == ["a"]


@cases(
    "stop, seconds",
    session_ended=((1, "archive", False), 1.5 - TOOL_OVERHEAD - MIN_LATENCY),
    read_refused=((1, "fail", "list", 403), 1.5 - TOOL_OVERHEAD),
)
def test_queued_call_does_not_start_when_a_call_finishes_as_a_reconnect_stops_the_run(
    stop: Step, seconds: float
) -> None:
    steps = [*requiring_action(Call("a", seconds=seconds), B), stop, (1, "close_stream")]

    trace = run(steps)

    assert trace.times("send")[-1] == trace.times("list")[-1], (
        "the last post and the last read should happen at the same time"
    )
    assert trace.started == ["a"]


@pytest.mark.parametrize("at, ended", [(0, 30.5), (1, 31.5)], ids=["in_history", "live"])
@cases(
    "end",
    end_turn=("end_turn", PRIMARY, "end_turn"),
    refusal=("end_turn", PRIMARY, "refusal"),
    budget_reached=("end_turn", PRIMARY, "budget_reached"),
    unknown_reason=("end_turn", PRIMARY, "a_future_reason"),
    retries_exhausted=("exhaust_retries",),
)
def test_stops_max_idle_after_the_turn_ends_and_the_session_is_read_again(end: Step, at: float, ended: float) -> None:
    steps = [(0, "start_turn"), (at, *end)]

    trace = run(steps, max_idle=30)

    assert trace.kinds == ["stream", "get", "list", "stream", "get", "list"]
    assert trace.times("stream") == about([0, ended])
    assert trace.ended == about(ended)


@ON_A_REAL_CLOCK
def test_stops_when_idle_on_a_real_clock(backend: str) -> None:
    trace = run(ENDED_TURN, backend=backend, max_idle=0, until=30)

    assert trace.ended is not None


def test_stays_attached_to_an_idle_session_when_max_idle_is_none() -> None:
    trace = run(ENDED_TURN, max_idle=None, until=2000)

    assert trace.ended is None


@cases(
    "steps",
    no_events=[],
    another_clients_call=requiring_action(UNOWNED_A),
    # The history leaves out a status the runner does not know, so the session's status shows it.
    unknown_status_event=[
        *ENDED_TURN,
        (30, "emit_other_event", "session.status_of_the_future"),
        (30, "set_retrieved_status", "of_the_future"),
    ],
    new_turn_lost=[*ENDED_TURN, (30, "lose", 2), (30, "start_turn")],
    unknown_retrieved_status=[*ENDED_TURN, (30, "set_retrieved_status", "of_the_future")],
    unconfirmed_call=requiring_action(ASK_A),
    unconfirmed_call_listed_again=[*requiring_action(ASK_A), (1, "exhaust_retries"), (5, "require_action")],
    unconfirmed_call_when_a_subagent_ends=[
        *requiring_action(CHILD_A),
        (1, "interrupt", CHILD),
        (1, "emit_calls", ASK_B),
        (1, "require_action"),
        (5, "terminate_thread"),
    ],
)
def test_stays_attached_while_the_session_may_still_need_it(steps: list[Step]) -> None:
    trace = run(steps, max_idle=60, until=2000)

    assert trace.ended is None


@cases(
    "steps",
    running=[(30, "start_turn")],
    rescheduled=[(30, "lose"), (30, "start_turn"), (31, "reschedule")],
    unknown_status_event=[(30, "emit_other_event", "session.status_of_the_future")],
)
def test_does_not_count_down_while_the_session_is_not_idle(steps: list[Step]) -> None:
    trace = run([*ENDED_TURN, *steps], max_idle=60, until=500)

    assert trace.times("stream") == [0]


@cases(
    "steps, ended",
    interrupted_call=([*requiring_action(Call("a", seconds=100)), (50, "interrupt")], 110.5),
    queued_calls=([*requiring_action(A_FOR_10S, Call("b", seconds=100)), (1, "exhaust_retries")], 170.5),
    failing_post=([*requiring_action(A), (0, "fail", "send", 503, 7), (0.5, "exhaust_retries")], 151.5),
)
def test_countdown_starts_when_the_last_call_has_finished(steps: list[Step], ended: float) -> None:
    trace = run(steps, max_idle=60)

    assert trace.ended == about(ended)


def test_countdown_starts_when_the_page_with_the_idle_is_read() -> None:
    a_second_page = [(0, "emit_other_event", "agent.tool_result")]

    trace = run([*ENDED_TURN, *a_second_page], max_idle=60, latency=2, page_size=4)

    assert trace.kinds[:4] == ["stream", "get", "list", "list"]
    assert trace.times("stream") == about([0, 66.5])


@cases(
    "steps, ended",
    new_turn=([*ENDED_TURN, (30, "start_turn"), (40, "end_turn")], 100.5),
    lost_turn_once_read=([*ENDED_TURN, (30, "lose", 9), (30, "start_turn"), (40, "end_turn")], 121.5),
    subagent_terminated=([*requiring_action(CHILD_A), (0, "interrupt"), (30, "terminate_thread")], 90.5),
    subagent_ended_its_turn=([*IDLE_WHILE_A_SUBAGENT_RUNS, (90, "end_turn", CHILD)], 150.5),
    subagent_requires_action=(
        [*IDLE_WHILE_A_SUBAGENT_RUNS, (20, "emit_calls", UNOWNED_CHILD_A), (30, "require_action", CHILD)],
        90.5,
    ),
    retrieved_as_running=([*IDLE_WHILE_A_SUBAGENT_RUNS, (30, "close_stream"), (40, "terminate_thread", False)], 91.5),
)
def test_countdown_starts_over_when_the_session_or_a_thread_has_been_active(steps: list[Step], ended: float) -> None:
    trace = run(steps, max_idle=60)

    assert trace.ended == about(ended)


@cases(
    "steps, ended",
    session_updated=([*ENDED_TURN, (30, "emit_other_event", "session.updated")], 60.5),
    pending_message=([*ENDED_TURN, (30, "send_message")], 60.5),
    interrupt=([*ENDED_TURN, (30, "emit_other_event", "user.interrupt")], 60.5),
    workflow_event=([*ENDED_TURN, (30, "emit_other_event", "workflow_run.status_running")], 60.5),
    unknown_event=([*ENDED_TURN, (30, "emit_other_event", "a.future_event")], 60.5),
    reconnect=([*ENDED_TURN, (30, "close_stream")], 61),
    reconnect_after_unknown_status_event=(
        [*ENDED_TURN, (30, "emit_other_event", "session.status_of_the_future"), (40, "close_stream")],
        61,
    ),
    duplicates=([*ENDED_TURN, (30, "duplicate", 9)], 60.5),
    reordered_events_listed_in_order=(
        [*requiring_action(CHILD_A), (1, "reorder"), (1, "terminate_thread"), (2, "end_turn"), (30, "close_stream")],
        63,
    ),
    another_clients_call=([*requiring_action(UNOWNED_A), (1, "exhaust_retries")], 61.5),
    subagent_call=(
        [*IDLE_WHILE_A_SUBAGENT_RUNS, (30, "emit_calls", UNOWNED_CHILD_A), (31, "terminate_thread", False)],
        60.5,
    ),
    subagent_running=(
        [
            *requiring_action(CHILD_A),
            (0, "exhaust_retries"),
            (10, "process_input", CHILD),
            (11, "terminate_thread", False),
        ],
        60.5,
    ),
)
def test_countdown_continues_after_events_that_give_the_runner_no_call_to_run(steps: list[Step], ended: float) -> None:
    trace = run(steps, max_idle=60)

    assert trace.ended == about(ended)


@cases(
    "outage, ended",
    last_connection_retried=([(30, "fail", "stream", 503, 3)], 67.5),
    outage_spans_the_end=([(59, "fail", "list", 503, 2), (59, "close_stream")], 62.5),
)
def test_idle_stop_waits_for_a_connection_that_succeeds(outage: list[Step], ended: float) -> None:
    trace = run([*ENDED_TURN, *outage], max_idle=60)

    assert trace.ended == about(ended)


@pytest.mark.parametrize(
    "closed, retrieved, ended",
    [param(60, [2, 62.5, 69.5], 73.5, id="began_before"), param(64, [2, 66.5], 70.5, id="began_after")],
)
def test_only_reads_that_began_after_the_countdown_ended_stop_the_runner(
    closed: float, retrieved: list[float], ended: float
) -> None:
    steps = [*ENDED_TURN, (closed, "close_stream")]

    trace = run(steps, max_idle=60, latency=2)

    assert trace.times("get") == about(retrieved)
    assert trace.ended == about(ended)


def test_call_made_between_the_last_reads_before_an_idle_stop_runs() -> None:
    steps = [*IDLE_WHILE_A_SUBAGENT_RUNS, (70, "emit_calls", CHILD_A), (70, "require_action", CHILD)]

    trace = run(steps, max_idle=60, latency=2)

    assert trace.started == ["a"]


def test_call_that_reaches_the_stream_during_the_last_reads_does_not_delay_the_idle_stop() -> None:
    steps = [*ENDED_TURN, (0, "deliver_in_one_chunk"), (72, "start_turn"), (72, "emit_calls", A)]

    trace = run(steps, max_idle=60, latency=2)

    assert trace.times("list")[-1] == about(70.5)
    assert trace.ended == about(72.5)
    assert trace.started == []


def test_zero_max_idle_does_not_reconnect_without_backoff_while_a_subagent_runs() -> None:
    trace = run(IDLE_WHILE_A_SUBAGENT_RUNS, max_idle=0, until=30)

    assert trace.times("stream") == about([0, 0.5, 1.5, 3.5, 7.5, 15.5, 25.5])


@IN_HISTORY_OR_LIVE
@pytest.mark.parametrize("calls, started", [((A, B), ["a"]), ((A, UNOWNED_B), [])], ids=["ran", "skipped"])
def test_no_call_starts_after_the_one_at_which_the_consumer_stops_iterating(
    calls: tuple[Call, ...], started: list[str], at: float
) -> None:
    steps = [(0, "deliver_in_one_chunk"), *requiring_action(*calls, at=at)]

    trace = run(steps, consumer=stop_at_the_first_call)

    assert trace.started == started


@pytest.mark.parametrize("at", [2.2, 3, 5, 7], ids=["backoff", "stream", "get", "list"])
def test_consumer_cancelled_during_a_backoff_or_a_read_exits_at_once(at: float) -> None:
    trace = run([(0, "fail", "stream", 503), (at, "cancel_consumer")], latency=2)

    assert trace.exited == about(at)


def test_cancelled_consumer_does_not_cut_a_post_short() -> None:
    trace = run([*requiring_action(A), (6.5, "cancel_consumer")], latency=2)

    assert trace.statuses("send") == [200]
    assert trace.exited == about(8)


@pytest.mark.parametrize("until", [0.5, 1.5, 2.5, 5, 1000], ids=["stream", "get", "list", "tool", "idle_stop"])
def test_nothing_is_logged_as_failed_for_a_cancelled_consumer_or_an_idle_stop(
    until: float, caplog: pytest.LogCaptureFixture
) -> None:
    run([*requiring_action(A_FOR_10S), (0, "exhaust_retries")], until=until, latency=1)

    assert [record.message for record in caplog.records if record.levelno >= logging.WARNING] == []


def test_runner_stops_while_a_cancelled_consumer_is_still_shielded() -> None:
    async def shielded(runner: SessionToolRunner) -> None:
        async for _ in runner:
            with anyio.CancelScope(shield=True):
                await anyio.sleep(500)

    steps = [
        *requiring_action(A, Call("b", seconds=10), Call("c")),
        (1, "cancel_consumer"),
        (1, "fail", "send", 503, 100),
    ]

    trace = run(steps, consumer=shielded)

    assert trace.started == ["a", "b"]
    assert trace.times("send") == about([0, 1, 2, 4, 8, 16])


@pytest.mark.parametrize("stop", ["terminate", "cancel_consumer"])
def test_tools_are_closed_once_in_order_after_the_running_call_finishes(stop: str) -> None:
    order: list[str] = []
    slow = cleaning_up_for(10, order)

    async def aclose() -> None:
        await anyio.sleep(1)
        order.append("async close")

    tools = [Tool("bash", slow, close=lambda: order.append("close")), Tool("unused", slow, close=aclose)]

    run([*requiring_action(A), (1, stop)], tools=tools)

    assert order == ["cleaned up", "close", "async close"]


def test_both_of_two_tools_with_one_name_are_closed() -> None:
    closed: list[str] = []
    first = Tool("bash", returning(""), close=lambda: closed.append("first"))
    last = Tool("bash", returning(""), close=lambda: closed.append("last"))

    run(requiring_action(A), tools=[first, last])

    assert closed == ["first", "last"]


@pytest.mark.skipif(PYDANTIC_V1, reason="tool functions are only supported with pydantic v2")
def test_context_manager_tool_is_exited_after_it_ran() -> None:
    order: list[str] = []

    @asynccontextmanager
    async def bash() -> AsyncIterator[Callable[[], Awaitable[None]]]:
        async def call() -> None:
            order.append("ran")

        order.append("enter")
        yield call
        order.append("exit")

    tool = beta_async_tool(name="bash", input_schema={"type": "object"})(cast(Any, bash))

    run([*requiring_action(Call("a", "bash", extra={"input": {}})), (1, "terminate")], tools=[tool])

    assert order == ["enter", "ran", "exit"]


@pytest.mark.skipif(PYDANTIC_V1, reason="tool functions are only supported with pydantic v2")
def test_cancel_during_context_manager_enter_does_not_break_later_calls() -> None:
    @asynccontextmanager
    async def bash() -> AsyncIterator[Callable[[], Awaitable[str]]]:
        async def call() -> str:
            return "ran"

        await anyio.sleep(3)
        yield call

    tool = beta_async_tool(name="bash", input_schema={"type": "object"})(cast(Any, bash))
    a, b = (Call(id, extra={"input": {}}) for id in "ab")
    steps = [*requiring_action(a), (1, "interrupt"), (10, "start_turn"), (10, "emit_calls", b)]

    trace = run(steps, tools=[tool], until=20)

    assert (trace.texts_sent("a"), trace.texts_sent("b")) == ([STOPPED], ["ran"])


def with_the_method(client: AsyncAnthropic, session_id: str, **options: Any) -> SessionToolRunner:
    return client.beta.sessions.events.tool_runner(session_id, **options)


def test_tool_runner_method_builds_a_runner_with_the_default_options(async_client: AsyncAnthropic) -> None:
    tools = [Tool("bash", returning(""))]

    runner = async_client.beta.sessions.events.tool_runner("sesn_1", tools=tools)

    assert isinstance(runner, SessionToolRunner)
    assert (runner.session_id, runner.tools, runner.max_idle, runner.extra_headers) == ("sesn_1", tools, 60, None)


def test_runner_of_the_tool_runner_method_uses_the_options_it_is_given() -> None:
    trace = run(ENDED_TURN, runner=with_the_method, max_idle=10, environment_key="env_key")

    assert trace.ended == about(10.5)
    assert set(trace.headers("authorization")) == {"Bearer env_key"}


@cases(
    "limit, started_at",
    default=(not_given, [(0, "c"), (20, "a"), (20, "d"), (30, "b")]),
    no_limit=(None, [(0, "a"), (0, "c"), (10, "b"), (20, "d")]),
)
def test_runner_of_the_tool_runner_method_runs_one_call_at_a_time_unless_given_a_higher_limit(
    limit: int | None | NotGiven, started_at: list[tuple[float, str]]
) -> None:
    trace = run(C_AND_D_THEN_A_AND_B, runner=with_the_method, max_concurrent_calls=limit)

    assert sorted(trace.started_at) == started_at


def test_second_iteration_handles_a_call_that_the_session_still_waits_on_again() -> None:
    steps = [*requiring_action(A), (0, "fail", "send", 403), (1, "exhaust_retries")]

    trace = run(steps, max_idle=10, consumer=until_done_twice)

    assert trace.started_at == [(0, "a"), (11.5, "a")]


def test_second_iteration_counts_down_from_its_own_start() -> None:
    trace = run(ENDED_TURN, max_idle=10, consumer=until_done_twice)

    assert trace.ended == about(21)


def test_attributes_set_before_iteration_are_used() -> None:
    def build_then_set(client: AsyncAnthropic, session_id: str, *, tools: Any) -> SessionToolRunner:
        runner = SessionToolRunner(client, "sesn_other", tools=[])
        runner.session_id, runner.tools, runner.max_idle = session_id, tools, 10
        runner.extra_headers = {"x-trace-id": "abc"}
        return runner

    steps = [*requiring_action(A), (1, "process_input"), (1, "end_turn")]

    trace = run(steps, runner=build_then_set)

    assert trace.started == ["a"]
    assert trace.ended == about(11.5)
    assert set(trace.headers("x-trace-id")) == {"abc"}


def test_max_idle_set_during_iteration_is_not_used() -> None:
    steps = [*requiring_action(A), (2, "interrupt")]

    trace = run(steps, max_idle=60, consumer=setting("max_idle", 10))

    assert trace.ended == about(62.5)


def test_tools_set_during_iteration_are_not_the_ones_that_run() -> None:
    trace = run(requiring_action(A, B), consumer=setting("tools", []))

    assert trace.started == ["a", "b"]


def test_tools_set_during_iteration_are_the_ones_that_are_closed() -> None:
    closed: list[str] = []
    old = Tool("bash", returning(""), close=lambda: closed.append("old"))
    new = Tool("bash", returning(""), close=lambda: closed.append("new"))

    run(requiring_action(A), tools=[old], consumer=setting("tools", [new]))

    assert closed == ["new"]


@cases(
    "environment_key, name, value",
    clients_credential=(None, "authorization", "Bearer api_key"),
    environment_key=("env_key", "authorization", "Bearer env_key"),
    extra_header=(None, "x-trace-id", "abc"),
    extra_header_with_an_environment_key=("env_key", "x-trace-id", "abc"),
    helper=(None, "x-stainless-helper", "session-tool-runner"),
    helper_with_an_environment_key=("env_key", "x-stainless-helper", "session-tool-runner"),
    beta=(None, "anthropic-beta", "managed-agents-2026-04-01"),
    beta_with_an_environment_key=("env_key", "anthropic-beta", "managed-agents-2026-04-01"),
)
def test_every_request_has_the_header(environment_key: str | None, name: str, value: str) -> None:
    trace = run(
        requiring_action(A),
        until=10,
        client_options={"api_key": "api_key"},
        environment_key=environment_key,
        extra_headers={"x-trace-id": "abc"},
    )

    assert set(trace.headers(name)) == {value}


def test_credential_is_the_one_that_the_client_had_when_the_runner_was_built() -> None:
    def build_then_rotate(client: AsyncAnthropic, session_id: str, *, tools: Any) -> SessionToolRunner:
        runner = SessionToolRunner(client, session_id, tools=tools)
        client.api_key = "rotated"
        return runner

    steps = [*requiring_action(A), (1, "close_stream")]

    trace = run(steps, until=10, client_options={"api_key": "original"}, runner=build_then_rotate)

    assert set(trace.headers("authorization")) == {"Bearer original"}


def test_empty_environment_key_is_rejected_when_the_runner_is_built(async_client: AsyncAnthropic) -> None:
    with pytest.raises(ValueError, match="non-empty"):
        SessionToolRunner(async_client, "sesn_1", tools=[], environment_key="")


def test_headers_set_during_iteration_are_sent_with_later_requests() -> None:
    steps = [*requiring_action(A, Call("b", seconds=1)), (2, "close_stream")]

    trace = run(steps, until=10, consumer=setting("extra_headers", {"x-trace-id": "abc"}))

    assert trace.kinds == ["stream", "get", "list", "send", "send", "stream", "get", "list"]
    assert trace.headers("x-trace-id") == [None, None, None, None, "abc", "abc", "abc", "abc"]


@cases(
    "closed, page_size, sent",
    next_read=(12, 1000, [None] * 5 + ["abc"] * 2),
    next_page_of_a_read=(10, 4, [None] * 9),
)
def test_each_read_has_the_headers_that_the_runner_has_when_it_begins(
    closed: float, page_size: int, sent: list[str | None]
) -> None:
    steps = [*requiring_action(Call("a", seconds=5)), (closed, "close_stream")]
    consumer = setting("extra_headers", {"x-trace-id": "abc"})

    trace = run(steps, consumer=consumer, latency=2, page_size=page_size, until=20)

    assert trace.headers("x-trace-id") == sent


@pytest.mark.skipif(PYDANTIC_V1, reason="reads the fields of pydantic v2 models")
@pytest.mark.parametrize("stop_reason", [session_idle.StopReason, thread_idle.StopReason], ids=["session", "thread"])
def test_stop_reasons_track_generated_api_types(stop_reason: Any) -> None:
    still_waiting = {"requires_action", "retries_exhausted"}
    not_waiting = {"end_turn", "budget_reached", "refusal"}

    assert type_names(stop_reason) == still_waiting | not_waiting, (
        "Decide in `SessionView.apply` whether the session waits on calls after the new stop reason, then list it here."
    )


@pytest.mark.skipif(PYDANTIC_V1, reason="reads the fields of pydantic v2 models")
def test_tool_events_track_generated_api_types() -> None:
    events = {name for name in type_names(BetaManagedAgentsStreamSessionEvents) if "tool" in name}

    assert events == {
        *("agent.tool_use", "agent.custom_tool_use", "user.tool_confirmation"),
        *("agent.tool_result", "user.tool_result", "user.custom_tool_result"),
        *("agent.mcp_tool_use", "agent.mcp_tool_result"),
    }, "Decide in `SessionView.apply` whether the new event makes or resolves tool calls, then list it here."


@pytest.mark.skipif(PYDANTIC_V1, reason="reads the fields of pydantic v2 models")
def test_history_event_types_track_generated_api_types() -> None:
    events = {name for name in type_names(BetaManagedAgentsSessionEvent) if "tool" in name or "status_" in name}
    events -= {name for name in events if name.startswith(("agent.mcp_", "workflow_run."))}

    assert events == set(HISTORY_EVENT_TYPES), (
        "If `SessionView.apply` acts on the new event, add it to `HISTORY_EVENT_TYPES` in `_beta_session_runner.py` "
        "and in this file. Otherwise exclude it here."
    )


@pytest.mark.skipif(PYDANTIC_V1, reason="reads the fields of pydantic v2 models")
def test_agent_toolset_tools_track_generated_api_types() -> None:
    tools = {"bash", "edit", "read", "write", "glob", "grep", "web_fetch", "web_search"}

    assert type_names(BetaManagedAgentsAgentToolConfig) == tools, (
        "Decide in `SessionView.concurrency_group_of` whether the new tool changes files, then list it here."
    )


@pytest.mark.parametrize(
    "name",
    [
        "BetaAnyRunnableTool",
        "DEFAULT_MAX_IDLE",
        "DispatchedToolCall",
        "DispatchedToolResultParams",
        "DispatchedToolUseEvent",
        "MANAGED_AGENTS_BETA",
        "SessionToolRunner",
        "download_session_skills",
    ],
)
def test_public_name_is_exported_from_the_environments_package(name: str) -> None:
    assert name in environments.__all__
    assert hasattr(environments, name)
