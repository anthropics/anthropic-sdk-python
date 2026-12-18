from __future__ import annotations

from collections.abc import AsyncIterator

import httpx2
import pytest

from ._fake_sessions_api import (
    CHILD,
    IMAGE,
    GRADER,
    PRIMARY,
    MAX_BODY,
    Call,
    Step,
    Event,
    Disabled,
    FakeSession,
    run,
    cases,
    target,
    running,
    is_fatal,
    wait_until,
    requiring_action,
)

URL = "http://api.test/v1/sessions/sesn_1"
A, ASK_A, CHILD_A = Call("a"), Call("a", permission="ask"), Call("a", thread=CHILD)
RESULT_OF_A: Event = {"type": "user.tool_result", "tool_use_id": "a"}
IDLE = ["session.thread_status_idle", "session.usage", "session.status_idle"]
RUNNING = ["session.status_running", "session.thread_status_running"]
EMIT_X, EMIT_Y = (0, "emit_other_event", "x"), (0, "emit_other_event", "y")


def session_after(
    steps: list[Step], *, custom_permissions: bool = True, self_hosted: bool = False, async_tools: str | None = None
) -> FakeSession:
    session = FakeSession(
        latency=0,
        page_size=1000,
        custom_permissions=custom_permissions,
        lists_pending=True,
        self_hosted=self_hosted,
        async_tools=async_tools,
    )
    return apply(session, steps)


def apply(session: FakeSession, steps: list[Step]) -> FakeSession:
    for _, action, *args in steps:
        getattr(session, action)(*args)
    return session


def types(events: list[Event]) -> list[str]:
    return [event["type"] for event in events]


async def event_names(stream: httpx2.Response) -> list[str]:
    return [line.removeprefix("event: ") async for line in stream.aiter_lines() if line.startswith("event: ")]


@pytest.fixture
async def session() -> FakeSession:
    return session_after([])


@pytest.fixture
async def http(session: FakeSession) -> AsyncIterator[httpx2.AsyncClient]:
    async with httpx2.AsyncClient(transport=httpx2.MockTransport(session.handle)) as client:
        yield client


@pytest.fixture
async def stream(http: httpx2.AsyncClient) -> AsyncIterator[httpx2.Response]:
    async with http.stream("GET", f"{URL}/events/stream") as response:
        yield response


@cases(
    "before, step, appended",
    turn=([], (0, "start_turn"), [*RUNNING, "user.message"]),
    subagent=(running(PRIMARY), (0, "start_turn", CHILD), ["session.thread_created", RUNNING[1]]),
    grader=(running(PRIMARY), (0, "start_turn", GRADER), []),
    call=(running(PRIMARY), (0, "emit_calls", A), ["agent.tool_use"]),
    custom_call=(running(PRIMARY), (0, "emit_calls", Call("a", custom=True)), ["agent.custom_tool_use"]),
    subagent_server_call=(running(CHILD), (0, "emit_calls", Call("a", thread=CHILD, by_server=True)), []),
    end_of_turn=(running(PRIMARY), (0, "end_turn"), IDLE),
    pending_result=(requiring_action(A), (0, "send_result", "a"), []),
    processed_result=(
        [*requiring_action(A), (0, "send_result", "a")],
        (0, "process_input"),
        ["user.tool_result", *RUNNING],
    ),
    call_without_result=(requiring_action(A), (0, "continue_without_results"), RUNNING),
    interrupt=(requiring_action(A), (0, "interrupt"), ["agent.tool_result", "user.interrupt", *IDLE]),
    subagent_interrupt=(requiring_action(CHILD_A), (0, "interrupt", CHILD), ["session.thread_status_idle"]),
    subagent_termination=(requiring_action(CHILD_A), (0, "terminate_thread"), ["session.thread_status_terminated"]),
    subagent_termination_with_no_event=(requiring_action(CHILD_A), (0, "terminate_thread", False), []),
    terminated_subagent_resumes=(
        [*running(CHILD), (0, "terminate_thread")],
        (0, "resume_terminated_thread"),
        ["session.thread_status_running"],
    ),
    archive=(requiring_action(A), (0, "archive"), []),
    terminate=(
        requiring_action(A),
        (0, "terminate"),
        ["session.thread_status_terminated", "session.status_terminated"],
    ),
)
async def test_action_appends_its_events_to_the_log(before: list[Step], step: Step, appended: list[str]) -> None:
    session = session_after(before)
    length = len(session.log)

    apply(session, [step])

    assert types(session.log[length:]) == appended


@cases(
    "steps, stop_reason",
    blocked_on=(requiring_action(A, Call("b", custom=True)), {"type": "requires_action", "event_ids": ["b", "a"]}),
    denied=(requiring_action(A, Call("b", permission="deny")), {"type": "requires_action", "event_ids": ["a"]}),
    server_run=(requiring_action(A, Call("b", by_server=True)), {"type": "requires_action", "event_ids": ["a"]}),
    retries_exhausted=([*requiring_action(A), (0, "exhaust_retries")], {"type": "retries_exhausted"}),
    refused=([*running(PRIMARY), (0, "end_turn", PRIMARY, "refusal")], {"type": "refusal"}),
    early_end_turn=([*requiring_action(CHILD_A), (0, "end_turn"), (0, "emit_early_end_turn")], {"type": "end_turn"}),
)
async def test_session_idle_lists_the_calls_that_need_input_from_a_client(
    steps: list[Step], stop_reason: Event
) -> None:
    session = session_after(steps)

    assert session.log[-1]["stop_reason"] == stop_reason


async def test_interrupt_of_a_subagent_that_requires_action_lists_its_resolved_call_before_the_turn_ends() -> None:
    session = session_after(requiring_action(CHILD_A))

    session.interrupt()

    stale, _usage, final = session.log[-3:]
    assert stale["stop_reason"] == {"type": "requires_action", "event_ids": ["a"]}
    assert final["stop_reason"] == {"type": "end_turn"}


@pytest.mark.parametrize(
    "custom, custom_permissions, shown", [(False, False, "allow"), (True, False, None), (True, True, "allow")]
)
async def test_custom_call_shows_its_permission_only_with_custom_permissions(
    custom: bool, custom_permissions: bool, shown: str | None
) -> None:
    session = session_after(running(PRIMARY), custom_permissions=custom_permissions)

    session.emit_calls(Call("a", custom=custom))

    assert session.log[-1].get("evaluated_permission") == shown


@pytest.mark.parametrize(
    "async_tools, by_server, results",
    [("enabled", False, [("a", CHILD)]), ("enabled", True, []), (None, False, [])],
)
async def test_result_that_closes_a_subagents_call_is_shown_only_with_async_tools(
    async_tools: str | None, by_server: bool, results: list[tuple[str, str]]
) -> None:
    steps = [*running(CHILD), (0, "emit_calls", Call("a", thread=CHILD, by_server=by_server))]
    session = session_after(steps, async_tools=async_tools)

    session.interrupt(CHILD)

    shown = [event for event in session.log if event["type"] == "agent.tool_result"]
    assert [(event["tool_use_id"], event["session_thread_id"]) for event in shown] == results


async def test_result_of_a_subagents_allowed_call_that_the_server_ran_is_not_shown() -> None:
    call = Call("a", thread=CHILD, by_server=True, permission="ask")
    then = [(0, "confirm", "a", "allow"), (0, "process_input", CHILD), (0, "write_server_result", CHILD)]

    session = session_after([*requiring_action(call), *then], async_tools="enabled")

    assert "agent.tool_result" not in types(session.log)


@cases(
    "before, step",
    subagent_with_no_turn=([], (0, "start_turn", CHILD)),
    call_with_no_turn=([], (0, "emit_calls", A)),
    require_action_for_no_call=(running(PRIMARY), (0, "require_action")),
    process_no_input=(requiring_action(A), (0, "process_input")),
    end_with_an_unresolved_call=(requiring_action(A), (0, "end_turn")),
    confirm_an_allowed_call=(requiring_action(A), (0, "confirm", "a", "allow")),
    result_of_an_unconfirmed_call=(requiring_action(ASK_A), (0, "send_result", "a")),
    primary_thread_acts_while_graded=(running(GRADER), (0, "end_turn")),
    resume_a_running_subagent=(running(CHILD), (0, "resume_terminated_thread")),
    archive_while_running=(running(PRIMARY), (0, "archive")),
    turn_after_archive=([(0, "archive")], (0, "start_turn")),
)
async def test_action_that_the_api_cannot_take_is_disabled(before: list[Step], step: Step) -> None:
    session = session_after(before)

    with pytest.raises(Disabled):
        apply(session, [step])


@cases(
    "steps",
    call_while_another_is_open=[*running(PRIMARY), (0, "emit_calls", A), (0, "emit_calls", Call("b"))],
    resume_with_only_calls_of_clients=[*requiring_action(A), (0, "resume")],
    close_a_call=[*running(PRIMARY), (0, "emit_calls", A), (0, "close_call", "a", "user.custom_tool_result")],
    process_the_result_of_a_call_after_an_unconfirmed_call=[
        *requiring_action(ASK_A, Call("b")),
        (0, "send_result", "b"),
        (0, "process_input"),
    ],
)
async def test_action_is_disabled_only_without_async_tools(steps: list[Step]) -> None:
    *before, step = steps
    session = session_after(before)
    session_after(steps, async_tools="enabled")

    with pytest.raises(Disabled):
        apply(session, [step])


@cases(
    "steps",
    require_action_while_the_server_runs_a_call=requiring_action(A, Call("b", by_server=True)),
    leave_a_call_without_a_result=[*requiring_action(A), (0, "continue_without_results")],
)
async def test_action_is_disabled_only_with_async_tools(steps: list[Step]) -> None:
    *before, step = steps
    session = session_after(before, async_tools="enabled")
    session_after(steps)

    with pytest.raises(Disabled):
        apply(session, [step])


@pytest.mark.parametrize("action", ["require_action", "write_server_result"])
async def test_action_is_disabled_only_in_a_self_hosted_session_that_waits_on_an_allowed_call(action: str) -> None:
    steps = [*running(PRIMARY), (0, "emit_calls", Call("x", by_server=True), A), (0, action)]
    session_after(steps)

    with pytest.raises(Disabled):
        session_after(steps, self_hosted=True)


@pytest.mark.parametrize(
    "steps, status",
    [
        ([], "idle"),
        (requiring_action(A), "idle"),
        ([*running(CHILD), (0, "exhaust_retries")], "running"),
        ([*running(PRIMARY), (0, "reschedule")], "rescheduling"),
        ([(0, "archive", False)], "terminated"),
        ([(0, "set_retrieved_status", "of_the_future")], "of_the_future"),
    ],
)
@pytest.mark.usefixtures("stream")
async def test_session_is_retrieved_with_the_status_of_its_threads(
    steps: list[Step], status: str, session: FakeSession, http: httpx2.AsyncClient
) -> None:
    apply(session, steps)

    response = await http.get(URL)

    assert response.json()["status"] == status


@cases(
    "page, lists_pending, listed, next_page",
    first_page=("0", True, RUNNING, "2"),
    last_page=("2", True, ["user.message", "user.message"], None),
    last_page_without_pending_input=("2", False, ["user.message"], None),
)
@pytest.mark.usefixtures("stream")
async def test_history_is_paged_and_can_end_with_the_pending_input(
    page: str,
    lists_pending: bool,
    listed: list[str],
    next_page: str | None,
    session: FakeSession,
    http: httpx2.AsyncClient,
) -> None:
    apply(session, [(0, "start_turn"), (0, "send_message")])
    session.lists_pending = lists_pending

    response = await http.get(f"{URL}/events", params={"page": page, "limit": 2})

    assert types(response.json()["data"]) == listed
    assert response.json()["next_page"] == next_page


@pytest.mark.usefixtures("stream")
async def test_history_and_pending_input_are_filtered_by_type(session: FakeSession, http: httpx2.AsyncClient) -> None:
    apply(session, [*requiring_action(ASK_A), (0, "send_message"), (0, "confirm", "a", "allow")])

    response = await http.get(f"{URL}/events", params={"types[]": ["agent.tool_use", "user.tool_confirmation"]})

    assert types(response.json()["data"]) == ["agent.tool_use", "user.tool_confirmation"]


@cases(
    "steps, fields, status, pending",
    waited_on=(requiring_action(A), {}, 200, ["user.tool_result"]),
    resolved=([*requiring_action(A), (0, "interrupt")], {}, 200, []),
    unconfirmed=(requiring_action(ASK_A), {}, 400, []),
    unknown_id=(requiring_action(A), {"tool_use_id": "b"}, 400, []),
    wrong_type=(requiring_action(Call("a", custom=True)), {}, 400, []),
    terminated_thread=([*requiring_action(CHILD_A), (0, "terminate_thread")], {}, 400, []),
    empty_text=(requiring_action(A), {"content": [{"type": "text", "text": ""}]}, 400, []),
    image_in_an_error=(requiring_action(A), {"content": [IMAGE], "is_error": True}, 400, []),
    too_large=(requiring_action(A), {"content": [{"type": "text", "text": "x" * MAX_BODY}]}, 413, []),
    archived=([*requiring_action(A), (0, "archive", False)], {}, 400, []),
    deleted=([*requiring_action(A), (0, "delete", False)], {}, 404, []),
    fault=([*requiring_action(A), (0, "fail", "send", 503)], {}, 503, []),
    committed_fault=([*requiring_action(A), (0, "fail", "send", 503, 1, True)], {}, 503, ["user.tool_result"]),
    fault_of_another_kind=([*requiring_action(A), (0, "fail", "list", 503)], {}, 200, ["user.tool_result"]),
)
@pytest.mark.usefixtures("stream")
async def test_result_is_kept_only_for_a_call_that_is_unresolved_and_allowed(
    steps: list[Step], fields: Event, status: int, pending: list[str], session: FakeSession, http: httpx2.AsyncClient
) -> None:
    apply(session, steps)

    response = await http.post(f"{URL}/events", json={"events": [{**RESULT_OF_A, **fields}]})

    assert response.status_code == status
    assert types(session.pending) == pending


@cases(
    "steps, received",
    in_order=([EMIT_X, EMIT_Y], ["x", "y"]),
    lost=([(0, "lose"), EMIT_X, EMIT_Y], ["y"]),
    duplicated=([EMIT_X, EMIT_Y, (0, "duplicate")], ["x", "y", "y"]),
    lost_and_so_not_duplicated=([(0, "lose"), EMIT_X, (0, "duplicate")], []),
    reordered=([(0, "reorder"), EMIT_X, EMIT_Y], ["y", "x"]),
    reordered_call_after_an_idle=(
        [*running(PRIMARY), (0, "reorder"), (0, "emit_calls", A), (0, "require_action")],
        [*RUNNING, "user.message", *IDLE, "agent.tool_use"],
    ),
    reordered_call_before_its_result=(
        [
            *running(PRIMARY),
            (0, "reorder"),
            (0, "emit_calls", Call("a", permission="deny")),
            (0, "write_server_result"),
        ],
        [*RUNNING, "user.message", "agent.tool_use", "agent.tool_result"],
    ),
    error_frame=([EMIT_X, (0, "close_stream", "error")], ["x", "error"]),
    archived=([(0, "archive")], ["session.status_terminated"]),
    archived_with_no_event=([(0, "archive", False)], []),
    deleted=([(0, "delete")], ["session.deleted"]),
)
async def test_stream_delivers_the_appends_that_its_faults_let_through(
    steps: list[Step], received: list[str], session: FakeSession, stream: httpx2.Response
) -> None:
    apply(session, [*steps, (0, "close_stream")])

    names = await event_names(stream)

    assert names == received


@pytest.mark.parametrize(
    "before, chunks", [([], 3), ([(0, "deliver_in_one_chunk")], 2)], ids=["separately", "in_one_chunk"]
)
async def test_queued_events_can_be_delivered_in_one_chunk(
    before: list[Step], chunks: int, session: FakeSession, stream: httpx2.Response
) -> None:
    apply(session, [*before, EMIT_X, EMIT_Y, (0, "close_stream")])

    received = [chunk async for chunk in stream.aiter_raw()]

    assert len(received) == chunks


@pytest.mark.parametrize(
    "status, fatal",
    [(400, True), (404, True), (408, False), (409, False), (429, False), (500, False), (200, False), ("reset", False)],
)
def test_client_errors_are_fatal_unless_they_are_temporary(status: int | str, fatal: bool) -> None:
    assert is_fatal(status) == fatal


@pytest.mark.parametrize(
    "event, id", [({"tool_use_id": "a"}, "a"), ({"custom_tool_use_id": "a"}, "a"), ({"type": "user.message"}, "")]
)
def test_target_is_the_call_that_an_input_is_about(event: Event, id: str) -> None:
    assert target(event) == id


def test_steps_are_applied_in_order_of_time_until_the_consumer_is_cancelled() -> None:
    steps = [(2, "end_turn"), (1, "start_turn"), (9, "start_turn")]

    trace = run(steps, until=5)

    assert trace.steps == [(1, "start_turn"), (2, "end_turn"), (5, "cancel_consumer")]
    assert (trace.cancelled, trace.ended) == (5, None)


def test_steps_after_a_wait_are_applied_once_its_condition_holds() -> None:
    steps = [*requiring_action(Call("a", seconds=3)), (1, *wait_until(lambda trace: trace.posts)), (1, "terminate")]

    trace = run(steps)

    assert trace.texts_sent("a") == ["ran a"]


def test_first_candidate_that_the_api_can_take_is_applied() -> None:
    def candidates(_session: FakeSession) -> list[Step]:
        return [("end_turn",), ("start_turn",), ("send_message",)]

    trace = run([(1, candidates)], until=5, skip_disabled=True)

    assert trace.steps == [(1, "start_turn"), (5, "cancel_consumer")]


def test_disabled_step_fails_the_run_unless_it_may_be_skipped() -> None:
    with pytest.raises(Disabled):
        run([(0, "end_turn")])
