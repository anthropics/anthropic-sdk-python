from __future__ import annotations

import os
import json
import base64
import asyncio
import logging
import threading
import traceback
from typing import Any
from pathlib import Path
from operator import itemgetter
from collections.abc import Callable
from typing_extensions import override

import anyio
import pytest
from pytest import param
from opentelemetry import trace as otel
from opentelemetry.trace import StatusCode

from anthropic import NotFoundError, AsyncAnthropic, AuthenticationError, PermissionDeniedError
from anthropic._compat import PYDANTIC_V1
from anthropic.lib.environments import EnvironmentWorker
from anthropic.lib.tools.agent_toolset import AgentToolContext

from ._schedules import run, sleep_in_thread
from .test_poller import WORK_SPAN, NO_CLIENT_RETRIES, traced
from ._fake_work_api import (
    SESSION,
    ENVIRONMENT,
    ENVIRONMENT_KEY,
    Fault,
    Trace,
    Variant,
    encoded,
    secret_of,
    agent_with_skills,
)
from ..tools._fake_sessions_api import CHILD, Call, Step, Tool, SyncTool, wait_until, once_started, requiring_action
from ..tools.test_open_telemetry import Spans, span_id, parent_id, attributes
from ..tools.test_session_runner import STOPPED, ENDED_TURN, ON_A_REAL_CLOCK, about

A, B = Call("a"), Call("b")
A_FOR_40S = Call("a", seconds=40)
FIRST_SUCCEEDS: Step = (0, "fail", "a", "heartbeat", None)
RESPONSE_LOST: Step = (0, "fail", "a", "heartbeat", "reset", 1, True)
DISPATCHED: Step = (0, "dispatch")
IDS = {"work_id": SESSION, "environment_id": ENVIRONMENT, "session_id": SESSION}
HANDLING = {"handle_item": IDS}

NO_CLEAR_RESPONSE = pytest.mark.parametrize("fault", ["reset", "hang", 500, 503])
REJECTS_EARLIER_TOKENS = Variant(rejects_earlier_tokens=True)
POLL_CLAIMS = Variant(rejects_earlier_tokens=True, poll_claims=True)
VARIANTS = pytest.mark.parametrize(
    "variant",
    [
        param(Variant(), id="plain"),
        param(Variant(issues_tokens=False), id="no_tokens"),
        param(Variant(accepts_earlier_heartbeat=True), id="earlier_heartbeat"),
        param(REJECTS_EARLIER_TOKENS, id="rejects_earlier_tokens"),
        param(Variant(rejects_earlier_tokens=True, accepts_earlier_heartbeat=True), id="both_earlier"),
        param(POLL_CLAIMS, id="poll_claims"),
    ],
)


def requeued_and_claimed(at: float) -> list[Step]:
    return [(at, "stop_from_outside", True), (at, "message"), (at, "other_worker_claims")]


def work_kinds(trace: Trace) -> list[str]:
    requests = trace.of("poll", "ack", "heartbeat", "stop")
    return [request.kind for request in requests if request.kind != "poll" or request.body]


def polls_after(trace: Trace, at: float) -> list[float]:
    return [time for time in trace.times("poll") if time > at]


def capturing(contexts: list[AgentToolContext]) -> Callable[[AgentToolContext], list[Tool]]:
    def tools(env: AgentToolContext) -> list[Tool]:
        contexts.append(env)
        return []

    return tools


def broken_tools(_env: AgentToolContext) -> list[Tool]:
    raise RuntimeError("the tools could not start")


@VARIANTS
def test_item_is_claimed_served_and_force_stopped_when_the_session_is_idle(variant: Variant) -> None:
    steps: list[Step] = [*requiring_action(A), (1, "process_input"), (2, "end_turn")]

    trace = run(steps, variant=variant, max_idle=10)

    assert work_kinds(trace) == ["poll", "ack", "heartbeat", "stop"]
    assert trace.started == [("a", "a")]
    assert json.loads(trace.of("stop")[0].http.content) == {"force": True}
    assert trace.times("stop") == about([12.5])


@pytest.mark.parametrize("ending", [("terminate",), ("archive",), ("delete",), ("cancel", "a")], ids=itemgetter(0))
def test_item_is_stopped_when_its_session_ends_or_the_worker_is_cancelled(ending: Step) -> None:
    trace = run([*ENDED_TURN, (5, *ending)])

    assert trace.times("stop") == about([5])


@pytest.mark.parametrize("ending", [("cancel", "a"), ("terminate",)], ids=["worker_cancelled", "session_ended"])
def test_running_call_is_cancelled_and_posted_and_no_other_starts(ending: Step) -> None:
    trace = run([*requiring_action(A_FOR_40S, B), (20, *ending)])

    assert trace.started == [("a", "a")]
    assert trace.times("send")[0] == about(20)
    assert trace.times("stop") == about([20])


@pytest.mark.parametrize(
    "steps, options",
    [
        param([], {"tools": broken_tools}, id="tools_factory_raises"),
        param([(0, "fail", "a", "get", 403)], {}, id="session_read_refused"),
        param([(0, "fail", "a", "list", 403)], {}, id="runner_refused"),
        param([(5, "close_stream", "bug")], {}, id="runner_raises"),
    ],
)
def test_item_that_fails_is_stopped_and_polling_continues(steps: list[Step], options: dict[str, Any]) -> None:
    trace = run([*requiring_action(A), *steps], **options)

    assert work_kinds(trace) == ["poll", "ack", "heartbeat", "stop"]
    assert polls_after(trace, 5)
    assert trace.errors == {}


@pytest.mark.parametrize("data", [{"type": "a_future_type"}, {"type": "a_future_type", "id": SESSION}])
def test_item_that_is_not_for_a_session_is_stopped_and_polling_continues(data: object) -> None:
    trace = run([(0, "enqueue", SESSION, data)], until=9)

    assert trace.kinds()[:5] == ["poll", "ack", "heartbeat", "stop", "poll"]


def test_failure_of_an_item_is_logged_with_its_cause(caplog: pytest.LogCaptureFixture) -> None:
    run(tools=broken_tools, until=5)

    assert "the tools could not start" in caplog.text


def test_item_is_stopped_and_polling_continues_after_a_heartbeat_raises_an_error_that_is_not_an_api_failure() -> None:
    trace = run([*requiring_action(A), FIRST_SUCCEEDS, (0, "fail", "a", "heartbeat", "bug", 99)])

    assert trace.times("stop")[0] == about(30)
    assert polls_after(trace, 30)


@pytest.mark.parametrize("body", ["html", "half_json"])
@pytest.mark.parametrize(
    "kind, applied",
    [("poll", False), ("ack", False), ("heartbeat", False), ("stop", False), ("send", False), ("send", True)],
)
def test_request_whose_response_is_not_json_is_repeated(kind: str, applied: bool, body: str) -> None:
    trace = run([*requiring_action(A), (0, "fail", "a", kind, body, 1, applied)], until=60)

    assert trace.statuses(kind)[:2] == [body, 200]
    assert trace.started == [("a", "a")]
    assert len(trace.of("send")) == (2 if kind == "send" else 1)
    assert trace.errors == {}


def test_run_raises_when_polling_is_refused() -> None:
    trace = run(environment_key="wrong")

    assert isinstance(trace.errors["a"], AuthenticationError)


@pytest.mark.parametrize("fault", ["reset", "hang", 408, 409, 429, 503])
def test_nothing_is_read_or_run_until_a_heartbeat_succeeds(fault: Fault) -> None:
    trace = run([*requiring_action(A), (0, "fail", "a", "heartbeat", fault, 2)], until=69)

    assert trace.kinds()[:6] == ["poll", "ack", "heartbeat", "heartbeat", "heartbeat", "get"]
    assert trace.started == [("a", "a")]


@pytest.mark.parametrize(
    "steps, options, kinds",
    [
        param([(0, "fail", "a", "ack", 403)], {"until": 4}, "poll ack poll", id="ack_failed"),
        param([(0, "fail", "a", "ack", "hang")], {"until": 5}, "poll ack", id="ack_cancelled"),
        param([(0, "other_worker_claims")], HANDLING, "heartbeat", id="claimed_by_another_worker"),
        param([DISPATCHED, (0, "stop_from_outside", True)], HANDLING, "heartbeat stop", id="stopped"),
        param([DISPATCHED, (0, "stop_from_outside")], HANDLING, "heartbeat stop", id="stopping"),
        param([], {"latency": 1, "until": 2.7}, "poll ack heartbeat stop", id="claim_cancelled"),
        param([(0, "fail", "a", "heartbeat", 503)], {"until": 0.5}, "poll ack heartbeat stop", id="retry_cancelled"),
        param([DISPATCHED, RESPONSE_LOST], HANDLING, "heartbeat heartbeat", id="response_to_the_claim_lost"),
    ],
)
def test_item_that_is_never_served_is_stopped_only_if_the_worker_may_hold_it(
    steps: list[Step], options: dict[str, Any], kinds: str
) -> None:
    trace = run([*requiring_action(A), *steps], **options)

    assert trace.kinds() == kinds.split()
    assert trace.errors == {}


def test_claim_is_tried_for_300_seconds_and_the_item_is_not_stopped() -> None:
    trace = run([*requiring_action(A), DISPATCHED, (0, "fail", "a", "heartbeat", 503, 999)], handle_item=IDS, until=999)

    assert set(trace.kinds()) == {"heartbeat"}
    assert trace.exited["a"] == about(300)


def test_worker_cancelled_during_a_heartbeat_does_not_stop_an_item_that_the_response_shows_as_lost() -> None:
    trace = run(requeued_and_claimed(20), latency=1, until=32.5)

    assert trace.statuses("heartbeat") == [200, 412]
    assert "stop" not in trace.kinds()


class CancelledByAsyncio(EnvironmentWorker):
    @override
    async def run(self) -> None:
        await asyncio.wait_for(super().run(), 2.7)


def test_worker_cancelled_by_asyncio_during_its_first_heartbeat_stops_the_item() -> None:
    trace = run(latency=1, until=9, worker=CancelledByAsyncio)

    assert trace.api.item.state == "stopped"


@pytest.mark.parametrize("ttl, times", [(300, [0, 30, 60]), (60, [0, 30, 60]), (20, [0, 10, 20])])
def test_heartbeats_are_sent_every_half_ttl_or_30_seconds_counted_from_when_one_is_sent(
    ttl: int, times: list[float]
) -> None:
    trace = run([DISPATCHED], handle_item=IDS, variant=Variant(ttl=ttl), latency=2)

    assert trace.times("heartbeat")[:3] == about(times)


def test_each_heartbeat_expects_the_time_that_the_one_before_returned() -> None:
    trace = run(until=70)

    first, second, third = trace.of("heartbeat")
    assert first.expected == "NO_HEARTBEAT"
    assert [second.expected, third.expected] == [first.body["last_heartbeat"], second.body["last_heartbeat"]]


@pytest.mark.parametrize("fault", ["reset", 408, 409, 429, 500])
@pytest.mark.parametrize(
    "jitter, times", [(0, [30, 30.5, 31.5, 33.5, 37.5, 45.5, 60.5, 75.5]), (1, [30, 31, 33, 37, 45, 61, 91, 121])]
)
def test_failed_heartbeat_is_repeated_with_backoff(fault: Fault, jitter: float, times: list[float]) -> None:
    trace = run([FIRST_SUCCEEDS, (0, "fail", "a", "heartbeat", fault, 7)], jitter=jitter)

    assert trace.times("heartbeat")[1:9] == about(times)
    assert trace.times("stop") == about([200])


@pytest.mark.parametrize("fault", ["hang", "endless"])
def test_heartbeat_that_gets_no_response_times_out_after_30_seconds(fault: Fault) -> None:
    trace = run([FIRST_SUCCEEDS, (0, "fail", "a", "heartbeat", fault)])

    assert trace.times("heartbeat")[1:3] == about([30, 61])


@NO_CLEAR_RESPONSE
@pytest.mark.parametrize("variant", [Variant(accepts_earlier_heartbeat=True), POLL_CLAIMS])
def test_lease_is_kept_when_the_api_accepts_the_repeat_of_a_heartbeat_whose_response_was_lost(
    fault: Fault, variant: Variant
) -> None:
    steps: list[Step] = [FIRST_SUCCEEDS, (0, "fail", "a", "heartbeat", fault, 1, True), *requiring_action(A, at=100)]

    trace = run(steps, variant=variant)

    assert trace.started == [("a", "a")]
    assert trace.times("stop") == about([200])


@pytest.mark.parametrize("call, at", [(A, 20), (A_FOR_40S, 0)], ids=["later_call", "running_call"])
def test_lease_is_kept_when_a_heartbeat_succeeds_after_the_event_loop_was_blocked_past_the_ttl(
    call: Call, at: float
) -> None:
    trace = run([(10, "block_event_loop", 400), *requiring_action(call, at=at)], until=100, latency=1)

    assert trace.started == [("a", "a")]
    assert trace.statuses("send") == [200]


def test_lease_is_kept_when_a_heartbeat_succeeds_after_the_ttl() -> None:
    trace = run(requiring_action(A), latency=5, variant=Variant(ttl=4))

    (stopped_at,) = trace.times("stop")
    assert trace.started == [("a", "a")]
    assert 200 <= stopped_at <= 206


@ON_A_REAL_CLOCK
def test_heartbeats_continue_while_a_sync_tool_blocks(backend: str) -> None:
    tool = SyncTool("bash", lambda _: str(threading.Event().wait(2)))
    steps = [*requiring_action(A), (0.1, *wait_until(lambda trace: trace.posts)), (0.1, "cancel", "a")]

    trace = run(steps, backend=backend, tools=[tool], variant=Variant(ttl=1), until=30)

    assert len([at for at in trace.times("heartbeat") if at < trace.times("send")[0]]) >= 4


@VARIANTS
def test_item_is_not_stopped_when_it_was_queued_again(variant: Variant) -> None:
    steps: list[Step] = [(5, "stop_from_outside", True), (6, "message"), (31, "cancel", "a")]

    trace = run([DISPATCHED, *steps], variant=variant, handle_item=IDS | {"work_secret": secret_of("token_0")})

    assert trace.statuses("heartbeat") == [200, 412]
    assert "stop" not in trace.kinds()
    assert trace.exited["a"] == about(30)


@NO_CLEAR_RESPONSE
@pytest.mark.parametrize("applied", [False, True])
@pytest.mark.parametrize("variant", [Variant(), Variant(accepts_earlier_heartbeat=True), REJECTS_EARLIER_TOKENS])
def test_lease_of_another_worker_is_not_extended_after_a_failed_heartbeat(
    fault: Fault, applied: bool, variant: Variant
) -> None:
    steps: list[Step] = [FIRST_SUCCEEDS, (0, "fail", "a", "heartbeat", fault, 1, applied), *requeued_and_claimed(30.5)]

    trace = run(steps, variant=variant)

    assert trace.statuses("heartbeat") == [200, fault, 412]
    assert (trace.api.item.state, trace.api.item.holder) == ("active", "other")


@NO_CLEAR_RESPONSE
def test_item_is_dropped_when_the_api_refuses_the_repeat_of_a_heartbeat_whose_response_was_lost(fault: Fault) -> None:
    steps: list[Step] = [FIRST_SUCCEEDS, (0, "fail", "a", "heartbeat", fault, 1, True), *requiring_action(A, at=100)]

    trace = run(steps)

    assert trace.statuses("heartbeat") == [200, fault, 412]
    assert trace.started == []
    assert "stop" not in trace.kinds()


@pytest.mark.parametrize("ttl", [300, 100])
def test_lease_is_lost_one_ttl_after_the_last_heartbeat_that_succeeded_was_sent(ttl: int) -> None:
    steps: list[Step] = [DISPATCHED, (35, "fail", "a", "heartbeat", 503, 999)]

    trace = run(steps, handle_item=IDS, variant=Variant(ttl=ttl), latency=2, until=999)

    assert trace.exited["a"] == about(30 + ttl)
    assert "stop" not in trace.kinds()


@pytest.mark.parametrize(
    "ending, lost",
    [
        param(requeued_and_claimed(5), True, id="lost"),
        param([(5, "stop_from_outside")], False, id="stopping"),
        param([(5, "stop_from_outside", True)], False, id="stopped"),
        param([(5, "fail", "a", "heartbeat", 403)], True, id="refused"),
    ],
)
def test_running_call_is_cancelled_and_posted_unless_lost_and_no_other_starts_when_the_lease_ends(
    ending: list[Step], lost: bool
) -> None:
    trace = run([*requiring_action(A_FOR_40S, B), *ending])

    assert trace.started == [("a", "a")]
    assert trace.api.session.trace.tool_ends["a"] == (about(30), "cancelled")
    assert trace.api.session.trace.texts_sent("a") == ([] if lost else [STOPPED])
    assert [*trace.times("send"), *trace.times("stop")] == about([] if lost else [30, 30])
    assert trace.times("poll")[1] == about(30)


@pytest.mark.parametrize(
    "steps, lost_at",
    [
        param([*requiring_action(A_FOR_40S), (1, "fail", "a", "heartbeat", 503, 99)], 20, id="expired"),
        param([*requiring_action(A), (0, "fail", "a", "send", 503, 99), *requeued_and_claimed(5)], 12, id="retrying"),
        param([*requiring_action(A), (0, "fail", "a", "send", "hang"), *requeued_and_claimed(5)], 12, id="in_flight"),
        param(
            [*requiring_action(A), (0, "fail", "a", "send", 503, 99), *requeued_and_claimed(5), (11, "cancel", "a")],
            12,
            id="retrying_after_a_cancel",
        ),
    ],
)
def test_no_result_is_sent_once_the_lease_is_lost(steps: list[Step], lost_at: float) -> None:
    trace = run(
        [DISPATCHED, *steps], handle_item=IDS, variant=Variant(ttl=20), latency=2, client_options=NO_CLIENT_RETRIES
    )

    assert [at for at in trace.times("send") if at >= lost_at] == []
    assert trace.exited["a"] < lost_at + 5


@ON_A_REAL_CLOCK
def test_result_of_a_sync_tool_that_returns_after_the_lease_was_lost_is_not_sent(backend: str) -> None:
    tool = SyncTool("bash", lambda _: str(threading.Event().wait(1.2)))
    steps = [DISPATCHED, *requiring_action(A), once_started(tool), *requeued_and_claimed(0.3)]

    trace = run(steps, backend=backend, handle_item=IDS, tools=[tool], variant=Variant(ttl=1), until=5)

    assert trace.exited["a"] > 1.2
    assert "send" not in trace.kinds()


@ON_A_REAL_CLOCK
def test_lease_is_lost_when_it_expires_while_a_cancelled_worker_waits_for_a_sync_tool(backend: str) -> None:
    tool = SyncTool("bash", lambda _: str(threading.Event().wait(1.5)))
    steps = [DISPATCHED, *requiring_action(A), once_started(tool), (0.3, "cancel", "a")]

    trace = run(steps, backend=backend, handle_item=IDS, tools=[tool], variant=Variant(ttl=1), until=5)

    assert trace.exited["a"] > 1.5
    assert not trace.of("send", "stop")


def test_running_call_is_cancelled_before_the_token_expires() -> None:
    steps = [*requiring_action(A_FOR_40S), (5, "expire_tokens", 200)]

    trace = run(steps, variant=Variant(stops_before_token_expiry=True))

    assert trace.api.session.trace.texts_sent("a") == [STOPPED]
    assert trace.times("stop") == about([30])


@pytest.mark.parametrize("seconds, sent, at", [(179, "finished", 179), (310, STOPPED, 180)], ids=["returns", "blocks"])
def test_sync_tool_delays_the_stop_before_the_token_expires_by_at_most_150_seconds(
    seconds: float, sent: str, at: float
) -> None:
    def blocking(_: object) -> str:
        sleep_in_thread(seconds)
        return "finished"

    steps = [*requiring_action(A), (1, "expire_tokens", 300)]

    trace = run(steps, tools=[SyncTool("bash", blocking)], variant=Variant(stops_before_token_expiry=True), until=400)

    assert trace.api.session.trace.texts_sent("a") == [sent]
    assert [*trace.times("send"), *trace.times("stop")] == about([at, at])
    assert trace.statuses("stop") == [200]


@ON_A_REAL_CLOCK
def test_blocked_sync_tool_is_abandoned_after_the_lease_ends(
    backend: str, monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> None:
    monkeypatch.setattr("anthropic.lib.tools._beta_session_runner.STOPPED_TOOL_TIMEOUT", 0.2)
    release = threading.Event()
    request.addfinalizer(release.set)
    tool = SyncTool("bash", lambda _: str(release.wait(5)))
    steps = [DISPATCHED, *requiring_action(A), once_started(tool), (0.3, "stop_from_outside")]

    trace = run(steps, backend=backend, handle_item=IDS, tools=[tool], variant=Variant(ttl=1), until=10)

    assert trace.api.session.trace.texts_sent("a") == [STOPPED]
    assert trace.statuses("stop") == [200]


@pytest.mark.parametrize("status", [400, 401, 403, 404, 412])
def test_item_is_not_stopped_when_a_heartbeat_is_refused(status: int) -> None:
    trace = run([FIRST_SUCCEEDS, (0, "fail", "a", "heartbeat", status)])

    assert work_kinds(trace) == ["poll", "ack", "heartbeat", "heartbeat"]
    assert trace.times("poll")[1] == about(30)


@pytest.mark.parametrize("at, status", [(0, 401), (0, 403), (5, 401), (5, 403), (5, 412)])
def test_handle_item_raises_the_refusal_of_the_first_heartbeat_only(at: float, status: int) -> None:
    trace = run([DISPATCHED, (at, "fail", "a", "heartbeat", status)], handle_item=IDS)

    assert getattr(trace.errors.get("a"), "status_code", None) == (status if at == 0 else None)
    assert trace.cancelled_at == {}
    assert "stop" not in trace.kinds()


def test_handle_item_raises_a_failure_whose_stop_outlasts_the_lease() -> None:
    steps: list[Step] = [DISPATCHED, (0, "fail", "a", "stop", "hang", 2)]

    trace = run(steps, handle_item=IDS, tools=broken_tools, variant=Variant(ttl=10))

    assert trace.exited["a"] > 10
    assert isinstance(trace.errors["a"], RuntimeError)


@pytest.mark.parametrize(
    "ending, at", [((5, "stop_from_outside"), 100), ((5, "cancel", "a"), 75)], ids=["stopping", "cancelled"]
)
def test_late_stop_is_sent_without_a_heartbeat(ending: Step, at: float) -> None:
    trace = run([ending], tools=[Tool("bash", anyio.sleep, lambda: anyio.sleep(70))])

    assert trace.times("heartbeat")[-1] < 31
    assert trace.times("stop") == about([at])


def test_worker_cancelled_during_the_backoff_of_a_heartbeat_stops_the_item_at_once() -> None:
    trace = run([(5, "fail", "a", "heartbeat", 503, 999)], until=30.2)

    assert trace.times("heartbeat") == about([0, 30])
    assert trace.times("stop") == about([30.2])


@pytest.mark.parametrize("sent_at", [0, 30], ids=["claim", "renewal"])
@pytest.mark.parametrize("cancelled_after, stopped_after", [(1, 6), (28, 30)])
def test_heartbeat_in_flight_delays_the_stop_by_at_most_5_seconds(
    sent_at: float, cancelled_after: float, stopped_after: float
) -> None:
    hangs: list[Step] = [(max(sent_at - 1, 0), "fail", "a", "heartbeat", "hang")]

    trace = run([DISPATCHED, *hangs], handle_item=IDS, until=sent_at + cancelled_after)

    assert trace.times("stop") == about([sent_at + stopped_after])


def test_item_is_not_stopped_when_the_heartbeat_in_flight_at_a_cancel_gets_a_412() -> None:
    trace = run([DISPATCHED, *requeued_and_claimed(5)], handle_item=IDS, latency=4, until=31)

    assert trace.statuses("heartbeat") == [200, 412]
    assert "stop" not in trace.kinds()


@pytest.mark.parametrize("fault, tries", [("reset", 6), ("hang", 5), ("endless", 1), (403, 1), (503, 6), ("bug", 1)])
def test_stop_that_never_succeeds_is_tried_at_most_6_times_and_for_at_most_a_minute(fault: Fault, tries: int) -> None:
    trace = run([(0, "fail", "a", "stop", fault, 99)], until=5)

    assert len(trace.of("stop")) == tries
    assert trace.exited["a"] < 66
    assert trace.errors == {}


@pytest.mark.parametrize(
    "stop, last_attempt, stops",
    [
        param((5, "terminate"), 10, [10], id="terminated_early"),
        param((20, "terminate"), 15, [20], id="terminated_late"),
        param((4, "cancel", "a"), 7, [], id="cancelled_early"),
        param((20, "cancel", "a"), 15, [20], id="cancelled_late"),
    ],
)
def test_failing_result_is_not_retried_after_the_lease_ttl(stop: Step, last_attempt: float, stops: list[float]) -> None:
    steps = [*requiring_action(A), (0, "fail", "a", "send", 503, 100), stop]

    trace = run(steps, variant=Variant(ttl=10), client_options=NO_CLIENT_RETRIES)

    assert trace.times("send")[-1] == about(last_attempt)
    assert trace.times("stop") == about(stops)


@pytest.mark.parametrize(
    "stop", [param((0.5, "terminate"), id="for_a_retry"), param((32, "cancel", "a"), id="when_the_runner_stops")]
)
def test_retry_window_shrinks_with_the_lease_ttl(stop: Step) -> None:
    steps = [*requiring_action(A), (20, "set_ttl", 40), (0, "fail", "a", "send", 503, 100), stop]

    trace = run(steps, client_options=NO_CLIENT_RETRIES)

    assert trace.times("send") == about([0, 1, 3, 7, 15, 31, 40])


@pytest.mark.parametrize(
    "ending, stopped_at", [((5, "cancel", "a"), 35), ((5, "stop_from_outside"), 60)], ids=["cancelled", "stopping"]
)
def test_failing_result_is_retried_for_30_seconds_after_a_cancel_or_the_end_of_the_lease(
    ending: Step, stopped_at: float
) -> None:
    steps = [*requiring_action(A), (0, "fail", "a", "send", 503, 100), ending]

    trace = run(steps, variant=Variant(ttl=100), client_options=NO_CLIENT_RETRIES)

    assert trace.times("stop") == about([stopped_at])


@pytest.mark.parametrize("fault", ["reset", 429, 503, "cut_off", "html", "half_json"])
def test_read_of_the_session_is_repeated_until_the_lease_ends(fault: Fault) -> None:
    trace = run([*requiring_action(A), (0, "fail", "a", "get", fault, 9)])

    assert trace.started == [("a", "a")]


def test_read_of_the_session_times_out_after_30_seconds() -> None:
    trace = run([*requiring_action(A), (0, "fail", "a", "get", "hang")], until=40)

    assert trace.started == [("a", "a")]


def test_read_of_the_session_ends_with_the_lease() -> None:
    trace = run([*requiring_action(A), (0, "fail", "a", "get", 503, 999), (5, "stop_from_outside")])

    assert trace.times("stop") == about([30])


def test_item_of_a_terminated_session_is_stopped_without_setup(tmp_path: Path) -> None:
    steps: list[Step] = [(0, "attach_skills", "one"), (0, "attach_memory", {}, tmp_path / "m"), (0, "terminate")]

    trace = run([DISPATCHED, *steps], handle_item=IDS, tools=broken_tools)

    assert trace.kinds() == ["heartbeat", "get", "stop"]
    assert trace.errors == {}


def test_tools_factory_is_called_for_each_item_with_a_context_of_its_own(tmp_path: Path) -> None:
    contexts: list[AgentToolContext] = []

    run([*ENDED_TURN, (70, "message")], max_idle=1, tools=capturing(contexts), workdir=tmp_path, max_file_bytes=9)

    first, second = contexts
    assert first is not second
    assert (first.workdir, first.max_file_bytes) == (tmp_path, 9)


def test_workdir_is_the_current_directory_at_construction_by_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    contexts: list[AgentToolContext] = []
    at_construction = os.getcwd()

    def worker(client: AsyncAnthropic, **options: Any) -> EnvironmentWorker:
        built = EnvironmentWorker(client, **options)
        monkeypatch.chdir(tmp_path)
        return built

    run(until=1, tools=capturing(contexts), workdir=None, worker=worker)

    assert [env.workdir for env in contexts] == [at_construction]


@pytest.mark.skipif(PYDANTIC_V1, reason="tool functions are only supported with pydantic v2")
def test_default_tools_are_the_agent_toolset_in_the_workdir(tmp_path: Path) -> None:
    (tmp_path / "note.txt").write_text("hello")
    read = Call("a", "read", extra={"input": {"file_path": "note.txt"}})

    trace = run(requiring_action(read), until=5, tools=None, workdir=tmp_path)

    assert "hello" in trace.of("send")[0].http.content.decode()


def test_skills_are_available_to_the_tools_and_removed_afterward(tmp_path: Path) -> None:
    steps: list[Step] = [*requiring_action(A), (0, "attach_skills", "one", "two")]
    found: list[list[str]] = []

    async def look(_input: object) -> str:
        found.append(sorted(os.listdir(tmp_path / "skills")))
        return ""

    run(steps, until=5, tools=[Tool("bash", look)], workdir=tmp_path)

    assert found == [["one", "two"]]
    assert os.listdir(tmp_path / "skills") == []


@pytest.mark.parametrize("kind", ["skill", "skill_content"])
def test_tools_run_when_a_skill_fails_to_download(tmp_path: Path, kind: str) -> None:
    steps: list[Step] = [(0, "attach_skills", "one", "two"), (0, "fail", "a", kind, 403)]

    trace = run([*steps, *requiring_action(A)], until=5, workdir=tmp_path)

    assert trace.statuses("skill_content")[-1] == 200
    assert trace.started == [("a", "a")]


def predefined(*skills: str) -> object:
    return {"type": "enabled", "predefined_agents": [agent_with_skills(*skills, version="2")]}


@pytest.mark.parametrize(
    "multiagent, downloaded",
    [
        param(
            {
                "type": "coordinator",
                "agents": [
                    agent_with_skills("two", "one", version="2"),
                    {"type": "advisor", "model": "a_model"},
                    agent_with_skills("two", "three", version="3"),
                ],
            },
            ["one/latest", "two/2", "three/3"],
            id="coordinator",
        ),
        param(
            {"type": "multiagent_20261001", "subagents": predefined("two"), "workflows": predefined("one", "three")},
            ["one/latest", "two/2", "three/2"],
            id="subagents_and_workflows",
        ),
        param(
            {"type": "multiagent_20261001", "subagents": {"type": "disabled"}, "workflows": predefined("three")},
            ["one/latest", "three/2"],
            id="subagents_disabled",
        ),
        param({"type": "a_future_type"}, ["one/latest"], id="unknown"),
    ],
)
def test_skills_of_subagents_are_downloaded_once_after_those_of_the_agent(
    multiagent: object, downloaded: list[str]
) -> None:
    trace = run([(0, "attach_skills", "one"), (0, "set_multiagent", multiagent)], until=5)

    assert ["/".join(request.http.url.path.split("/")[3::2]) for request in trace.of("skill")] == downloaded


@pytest.mark.parametrize("ending", [(5, "stop_from_outside"), (5, "cancel", "a")], ids=["stopping", "cancelled"])
def test_skills_are_removed_when_their_download_is_interrupted(tmp_path: Path, ending: Step) -> None:
    second_hangs: list[Step] = [(0, "fail", "a", "skill_content", fault) for fault in (None, "hang")]

    run([(0, "attach_skills", "one", "two"), *second_hangs, ending], until=60, workdir=tmp_path)

    assert os.listdir(tmp_path / "skills") == []


def test_heartbeats_continue_while_skills_download() -> None:
    trace = run([(0, "attach_skills", "one"), (0, "fail", "a", "skill_content", "hang")], until=70)

    assert trace.times("heartbeat") == about([0, 30, 60])


@pytest.mark.parametrize(
    "secret",
    [
        param(None, id="none"),
        param("", id="empty"),
        param(7, id="not_a_string"),
        param("!!! not base64 !!!", id="not_base64"),
        param("é", id="not_ascii"),
        param(base64.urlsafe_b64encode(b"\xff\xfe\xfd").decode(), id="not_text"),
        param(base64.urlsafe_b64encode(b"plain text").decode(), id="not_json"),
        param(encoded(["token_0"]), id="not_an_object"),
        param(encoded({"other_token": "token_0"}), id="no_token"),
        param(encoded({"sessions_token": ""}), id="empty_token"),
        param(encoded({"sessions_token": 7}), id="token_is_not_a_string"),
    ],
)
def test_item_uses_the_environment_key_when_its_secret_has_no_token(secret: object) -> None:
    trace = run([*requiring_action(A), (0, "set_secret", secret)], until=5)

    assert trace.started == [("a", "a")]
    assert {request.credential for request in trace.requests} == {ENVIRONMENT_KEY}


@pytest.mark.parametrize("padding", ["", "=="])
def test_secret_is_read_with_or_without_padding(padding: str) -> None:
    secret = encoded({"sessions_token": "token_0", "x": ">>>???"}) + padding

    trace = run([(0, "set_secret", secret)], until=5)

    assert trace.of("heartbeat")[0].credential == "token_0"


@pytest.mark.parametrize(
    "secret, warnings", [("not a payload", 1), (secret_of(""), 1), (None, 0), (secret_of("token_0"), 0)]
)
def test_only_a_secret_without_a_token_is_warned_about(
    secret: str | None, warnings: int, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.WARNING)

    run([(0, "set_secret", secret)], until=5)

    assert caplog.text.count("no sessions token could be extracted") == len(caplog.records) == warnings


@pytest.mark.parametrize("secret", [secret_of("token_0"), "not a payload"])
def test_secret_and_token_are_never_logged(secret: str, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG, logger="anthropic.lib")
    failures: list[Step] = [(0, "fail", "a", kind, 403, 9) for kind in ("list", "stop")]

    run([(0, "set_secret", secret), *failures], until=5)

    assert secret not in caplog.text
    assert "token_0" not in caplog.text


def test_secret_from_the_environment_is_not_in_the_locals_of_a_traceback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_WORK_SECRET", "not a payload")
    monkeypatch.delenv("ANTHROPIC_ENVIRONMENT_KEY", raising=False)

    trace = run(handle_item=IDS, environment_key=None)

    assert isinstance(trace.errors["a"], ValueError)
    frames = traceback.walk_tb(trace.errors["a"].__traceback__)
    assert "not a payload" not in repr([frame.f_locals for frame, _ in frames])


def test_api_key_and_custom_credentials_of_the_client_are_never_sent(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_CUSTOM_HEADERS", "Authorization: Bearer other\nX-Api-Key: other")

    trace = run(requiring_action(A), until=5)

    assert {request.credential for request in trace.requests} == {ENVIRONMENT_KEY, "token_0"}
    assert {request.http.headers.get("x-api-key") for request in trace.requests} == {None}


def test_polling_uses_the_environment_key_and_the_item_its_token_and_each_request_names_its_helper() -> None:
    trace = run([*requiring_action(A), (0, "attach_skills", "one")], until=5)

    assert [(r.kind, r.credential, r.http.headers["x-stainless-helper"]) for r in trace.requests] == [
        ("poll", ENVIRONMENT_KEY, "environments-work-poller"),
        ("ack", ENVIRONMENT_KEY, "environments-work-poller"),
        ("heartbeat", "token_0", "environments-worker"),
        ("get", "token_0", "environments-worker"),
        ("skill", "token_0", "environments-worker"),
        ("skill_content", "token_0", "environments-worker"),
        ("stream", "token_0", "environments-worker, session-tool-runner"),
        ("get", "token_0", "environments-worker, session-tool-runner"),
        ("list", "token_0", "environments-worker, session-tool-runner"),
        ("send", "token_0", "environments-worker, session-tool-runner"),
        ("stop", "token_0", "environments-worker"),
    ]


def test_every_request_has_the_extra_headers(tmp_path: Path) -> None:
    steps: list[Step] = [(0, "attach_skills", "one"), (0, "attach_memory", {"note.md": "v1"}, tmp_path / "notes")]

    trace = run([*steps, *requiring_action(A)], until=5, extra_headers={"x-trace-id": "trace"})

    assert {"skill", "skill_content", "memory_read", "send"} <= set(trace.kinds())
    assert {request.http.headers.get("x-trace-id") for request in trace.requests} == {"trace"}


def test_handle_item_serves_one_item_without_polling() -> None:
    trace = run([DISPATCHED, *requiring_action(A), (1, "process_input"), (2, "end_turn")], handle_item=IDS, max_idle=5)

    assert trace.started == [("a", "a")]
    assert work_kinds(trace) == ["heartbeat", "stop"]
    assert trace.cancelled_at == {}


@pytest.mark.parametrize(
    "arguments, variables", [({}, IDS), (IDS, dict.fromkeys(IDS, "other"))], ids=["variables", "arguments"]
)
def test_handle_item_takes_the_ids_from_its_arguments_or_else_the_environment(
    arguments: dict[str, str], variables: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ANTHROPIC_WORK_ID", variables["work_id"])
    monkeypatch.setenv("ANTHROPIC_ENVIRONMENT_ID", variables["environment_id"])
    monkeypatch.setenv("ANTHROPIC_SESSION_ID", variables["session_id"])

    trace = run([DISPATCHED, *requiring_action(A)], handle_item=arguments, environment_id="other", until=5)

    assert trace.started == [("a", "a")]


KEY, SECRET = "ANTHROPIC_ENVIRONMENT_KEY", "ANTHROPIC_WORK_SECRET"


@pytest.mark.parametrize(
    "arguments, workers_key, variables, credential",
    [
        param({"environment_key": "argument"}, "worker", {KEY: "variable"}, "argument", id="key_argument"),
        param({}, "worker", {KEY: "variable"}, "worker", id="workers_key"),
        param({}, None, {KEY: "variable"}, "variable", id="key_variable"),
        param({"work_secret": secret_of("argument")}, "worker", {SECRET: secret_of("variable")}, "argument"),
        param({"environment_key": "argument"}, None, {SECRET: secret_of("variable")}, "variable", id="secret_variable"),
        param({"work_secret": secret_of("token")}, None, {}, "token", id="secret_alone"),
        param({"work_secret": "not a payload"}, "worker", {}, "worker", id="secret_without_token"),
    ],
)
def test_handle_item_picks_its_credential(
    arguments: dict[str, str],
    workers_key: str | None,
    variables: dict[str, str],
    credential: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for name, value in variables.items():
        monkeypatch.setenv(name, value)

    trace = run(handle_item=IDS | arguments, environment_key=workers_key)

    assert {request.credential for request in trace.requests} == {credential}


@pytest.mark.parametrize(
    "arguments, message",
    [
        (IDS | {"work_id": None}, "work_id is required — pass it or set ANTHROPIC_WORK_ID"),
        (IDS | {"environment_id": ""}, "environment_id is required — pass it or set ANTHROPIC_ENVIRONMENT_ID"),
        (IDS | {"session_id": None}, "session_id is required — pass it or set ANTHROPIC_SESSION_ID"),
        (IDS, "environment_key is required when there is no work secret"),
        (IDS | {"work_secret": "not a payload"}, "the work secret carries no sessions token"),
        (IDS | {"work_secret": secret_of("")}, "the work secret carries no sessions token"),
    ],
)
def test_handle_item_raises_without_a_request_when_something_is_missing_or_empty(
    arguments: dict[str, str | None], message: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(KEY, "")
    monkeypatch.setenv(SECRET, "")

    trace = run(handle_item=arguments, environment_key=None)

    assert isinstance(trace.errors["a"], ValueError)
    assert message in str(trace.errors["a"])
    assert trace.requests == []


@pytest.mark.parametrize(
    "steps, options, error, message",
    [
        param([], {"tools": broken_tools}, RuntimeError, "the tools could not start", id="tools_factory_raises"),
        param([(0, "delete")], {}, NotFoundError, "404", id="session_deleted"),
        param([(5, "fail", "a", "list", 403), (5, "close_stream")], {}, PermissionDeniedError, "403", id="refused"),
    ],
)
def test_handle_item_stops_the_item_and_raises_its_failure(
    steps: list[Step], options: dict[str, Any], error: type[Exception], message: str
) -> None:
    trace = run([DISPATCHED, *steps], handle_item=IDS, **options)

    assert isinstance(trace.errors["a"], error)
    assert message in str(trace.errors["a"])
    assert trace.api.item.state == "stopped"


@pytest.mark.parametrize("steps", [requeued_and_claimed(5), [(5, "stop_from_outside")]], ids=["lost", "stopping"])
def test_handle_item_returns_when_the_lease_ends(steps: list[Step]) -> None:
    trace = run([DISPATCHED, *steps], handle_item=IDS)

    assert trace.cancelled_at == {}
    assert trace.errors == {}


@pytest.mark.parametrize(
    "refused, cleanup_seconds", [("stop", 0), ("heartbeat", 40)], ids=["at_the_stop", "during_the_cleanup"]
)
def test_handle_item_logs_a_failure_when_its_credential_has_ended(
    refused: str, cleanup_seconds: float, caplog: pytest.LogCaptureFixture
) -> None:
    steps: list[Step] = [(5, "fail", "a", "stream", 404), (5, "fail", "a", refused, 401), (5, "close_stream")]
    tool = Tool("bash", anyio.sleep, lambda: anyio.sleep(cleanup_seconds))

    trace = run([DISPATCHED, *steps], handle_item=IDS, tools=[tool])

    assert trace.cancelled_at == {}
    assert trace.errors == {}
    assert "NotFoundError" in caplog.text


@pytest.mark.parametrize("missing", ["environment_id", "environment_key"])
def test_run_needs_an_environment_id_and_key(missing: str) -> None:
    trace = run(**{missing: None})  # pyright: ignore[reportArgumentType]

    assert "environment_id and environment_key are required" in str(trace.errors["a"])
    assert trace.requests == []


def by_method(client: AsyncAnthropic, **options: Any) -> EnvironmentWorker:
    return client.beta.environments.work.worker(**options)


@pytest.mark.parametrize("worker", [EnvironmentWorker, by_method])
@pytest.mark.parametrize("value", [True, False])
def test_unrestricted_paths_is_rejected(worker: Callable[..., EnvironmentWorker], value: bool) -> None:
    with pytest.raises(TypeError, match="unrestricted_paths is no longer supported"):
        worker(AsyncAnthropic(api_key="key"), unrestricted_paths=value)


@pytest.mark.parametrize("worker", [EnvironmentWorker, by_method])
@pytest.mark.parametrize("options, stops", [({}, [60.5]), ({"max_idle": 7}, [7.5]), ({"max_idle": None}, [200])])
def test_max_idle_decides_when_the_item_of_an_idle_session_is_stopped(
    worker: Callable[..., EnvironmentWorker], options: dict[str, Any], stops: list[float]
) -> None:
    trace = run(ENDED_TURN, worker=worker, **options)

    assert trace.times("stop") == about(stops)


@pytest.mark.parametrize("worker", [EnvironmentWorker, by_method])
@pytest.mark.parametrize(
    "options, second_starts_at", [({}, 40), ({"max_concurrent_calls": 2}, 1), ({"max_concurrent_calls": None}, 1)]
)
def test_max_concurrent_calls_decides_when_the_call_of_a_second_thread_starts(
    worker: Callable[..., EnvironmentWorker], options: dict[str, Any], second_starts_at: float
) -> None:
    steps = [*requiring_action(Call("a", thread=CHILD, seconds=40)), (1, "emit_calls", B)]

    trace = run(steps, worker=worker, until=60, **options)

    assert [at for at, _, _ in trace.starts] == about([0, second_starts_at])


@pytest.mark.parametrize("worker", [EnvironmentWorker, by_method])
def test_max_concurrent_calls_below_one_is_rejected(worker: Callable[..., EnvironmentWorker]) -> None:
    with pytest.raises(ValueError, match=r"max_concurrent_calls must be at least 1, or None for no limit \(got 0\)"):
        worker(AsyncAnthropic(api_key="key"), max_concurrent_calls=0)


@pytest.mark.parametrize("worker", [EnvironmentWorker, by_method])
def test_tool_timeout_overrides_the_per_call_deadline(worker: Callable[..., EnvironmentWorker]) -> None:
    steps = [*requiring_action(Call("a", seconds=500))]

    trace = run(steps, worker=worker, tool_timeout=10, until=20)

    assert trace.api.session.trace.calls[0].is_error
    assert [at for at, _, _ in trace.starts] == about([0])


def test_worker_method_passes_its_options_on(tmp_path: Path) -> None:
    contexts: list[AgentToolContext] = []
    options: dict[str, Any] = {"workdir": tmp_path, "max_file_bytes": 9, "worker_id": "worker_7"}

    trace = run(until=1, worker=by_method, tools=capturing(contexts), extra_headers={"x-trace-id": "trace"}, **options)

    assert [(env.workdir, env.max_file_bytes) for env in contexts] == [(tmp_path, 9)]
    headers = trace.of("poll")[0].http.headers
    assert (headers["anthropic-worker-id"], headers["x-trace-id"]) == ("worker_7", "trace")


def test_each_item_has_a_span_that_is_current_while_it_is_handled() -> None:
    spans = Spans()
    current: list[int] = []

    def tools(_env: AgentToolContext) -> list[Tool]:
        current.append(span_id(otel.get_current_span()))
        return []

    with spans.provider.get_tracer("app").start_as_current_span("app") as app:
        run([*ENDED_TURN, (70, "message")], max_idle=1, tools=tools, client_options=traced(spans))

    first, second = spans.named(WORK_SPAN)
    assert current == [span_id(first), span_id(second)]
    assert parent_id(first) == span_id(app)


@pytest.mark.parametrize("request_kind", ["ack", "heartbeat", "stop"])
def test_requests_for_an_item_are_in_its_span(request_kind: str) -> None:
    spans = Spans()

    run(until=5, client_options=traced(spans))

    assert parent_id(spans.one(f"anthropic.environments.work.{request_kind}")) == span_id(spans.one(WORK_SPAN))


def test_handle_item_has_no_span_of_its_own() -> None:
    spans = Spans()

    run([DISPATCHED], handle_item=IDS, until=5, client_options=traced(spans))

    assert spans.named(WORK_SPAN) == []


@pytest.mark.parametrize(
    "steps, options, status, error_type",
    [
        param(ENDED_TURN, {}, StatusCode.OK, None, id="idle"),
        param([(5, "stop_from_outside")], {}, StatusCode.OK, None, id="stopping"),
        param([(5, "stop_from_outside", True)], {}, StatusCode.OK, None, id="stopped"),
        param([(0, "enqueue", SESSION, {"type": "a_future_type"})], {}, StatusCode.OK, None, id="not_for_a_session"),
        param([(0, "fail", "a", "get", 404)], {}, StatusCode.ERROR, "error", id="api_error"),
        param([], {"tools": broken_tools}, StatusCode.ERROR, "client_error", id="other_error"),
        param(requeued_and_claimed(5), {}, StatusCode.UNSET, None, id="lost"),
        param(
            [*requiring_action(A_FOR_40S), *requeued_and_claimed(5), (0, "fail", "a", "send", "bug")],
            {},
            StatusCode.UNSET,
            None,
            id="error_after_lost",
        ),
        param([(5, "fail", "a", "heartbeat", 403)], {}, StatusCode.UNSET, None, id="refused"),
        param([], {"until": 5}, StatusCode.UNSET, None, id="cancelled"),
    ],
)
def test_span_status_matches_how_the_item_ended(
    steps: list[Step], options: dict[str, Any], status: StatusCode, error_type: str | None
) -> None:
    spans = Spans()

    run(steps, client_options=traced(spans), **options)

    span = spans.one(WORK_SPAN)
    assert (span.status.status_code, attributes(span).get("error.type")) == (status, error_type)
