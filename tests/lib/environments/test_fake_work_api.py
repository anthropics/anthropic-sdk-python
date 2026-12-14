from __future__ import annotations

import time
from typing import Any
from functools import partial

import anyio
import pytest
import anyio.to_thread
from pytest import param

from ._schedules import run
from .test_worker import POLL_CLAIMS, REJECTS_EARLIER_TOKENS
from ._fake_work_api import Trace, Variant, timestamp, parse_time
from .test_worker_properties import ACK, POLL, READ, STOP, CLAIM, REQUEUED, HEARTBEAT, Scripted, failing, sleeping
from ..tools._fake_sessions_api import MIN_LATENCY, Call, Step, Disabled, requiring_action
from ..tools.test_session_runner import about

FIRST = ("heartbeat", "NO_HEARTBEAT")
PLAIN, ACCEPTS_EARLIER = Variant(), Variant(accepts_earlier_heartbeat=True)
REQUEUES_UNFINISHED = Variant(requeues_unfinished=True)
RESPONSE_LOST = failing("heartbeat", "reset", 1, True, after=1)
DISCONNECTED: list[Step] = [(0.5, "disconnect", "a", 5)]
STOPPED_AFTER_INPUT: list[Step] = [(0, "user_input"), (1, "stop_from_outside", True)]


def performed(actions: list[Step], steps: list[Step] | None = None, **options: Any) -> Trace:
    return run(steps or [], worker=partial(Scripted, actions), until=9999, **options)


@pytest.mark.parametrize(
    "actions, found",
    [
        param([POLL, POLL], [True, False], id="not_again_at_once"),
        param([POLL, sleeping(5), POLL], [True, True], id="again_without_an_ack"),
        param([POLL, ACK, sleeping(5), POLL], [True, False], id="not_again_after_an_ack"),
        param([POLL, HEARTBEAT, sleeping(5), POLL], [True, True], id="again_after_only_a_heartbeat"),
        param([POLL, sleeping(5)] * 4, [True, True, True, False], id="at_most_three_times"),
    ],
)
def test_poll_finds_the_item(actions: list[Step], found: list[bool]) -> None:
    trace = performed(actions)

    assert [bool(poll.body) for poll in trace.of("poll")] == found


@pytest.mark.parametrize(
    "steps, actions, variant, status",
    [
        param([], [ACK, ACK], PLAIN, 409, id="repeated_ack"),
        param([], [POLL, HEARTBEAT, ACK], PLAIN, 409, id="ack_of_an_active_item"),
        param([], [POLL, ACK, ACK], POLL_CLAIMS, 200, id="repeated_ack_when_polls_claim"),
        param([], [POLL, HEARTBEAT], PLAIN, 200, id="heartbeat_without_an_ack"),
        param([], [*CLAIM, HEARTBEAT], PLAIN, 200, id="heartbeat_after_the_latest"),
        param([], [*CLAIM, sleeping(999), HEARTBEAT], PLAIN, 200, id="late_heartbeat"),
        param([], [*CLAIM, FIRST], ACCEPTS_EARLIER, 412, id="second_claim"),
        param(RESPONSE_LOST, [*CLAIM, HEARTBEAT, HEARTBEAT], PLAIN, 412, id="heartbeat_after_an_earlier_one"),
        param(RESPONSE_LOST, [*CLAIM, HEARTBEAT, HEARTBEAT], ACCEPTS_EARLIER, 200, id="accepted_earlier_heartbeat"),
        param(REQUEUED, [*CLAIM, sleeping(9), HEARTBEAT], ACCEPTS_EARLIER, 412, id="earlier_delivery"),
        param(REQUEUED, [POLL, sleeping(9), HEARTBEAT], PLAIN, 200, id="earlier_token"),
        param(REQUEUED, [POLL, sleeping(9), HEARTBEAT], REJECTS_EARLIER_TOKENS, 412, id="rejected_earlier_token"),
        param([], [*CLAIM, FIRST], POLL_CLAIMS, 200, id="second_claim_when_polls_claim"),
        param([(5, "expire_tokens")], [*CLAIM, sleeping(9), HEARTBEAT], PLAIN, 401, id="expired_token"),
        param(DISCONNECTED, [POLL, sleeping(1), READ], PLAIN, "reset", id="disconnected"),
        param(DISCONNECTED, [POLL, sleeping(9), READ], PLAIN, 200, id="connected_again"),
        param([*failing("poll", 503), (5, "clear_faults")], [sleeping(9), POLL], PLAIN, 200, id="cleared_fault"),
        param([(MIN_LATENCY / 2, "block_event_loop", 50)], [ACK], PLAIN, "reset", id="blocked_event_loop"),
    ],
)
def test_status_of_the_last_request(steps: list[Step], actions: list[Step], variant: Variant, status: object) -> None:
    trace = performed(actions, steps, variant=variant)

    assert trace.requests[-1].status == status


@pytest.mark.parametrize(
    "steps, actions, variant, state, delivery",
    [
        param([], [*CLAIM, ("stop", False)], PLAIN, "stopping", 0, id="graceful_stop"),
        param([], [*CLAIM, STOP, ("stop", False)], PLAIN, "stopped", 0, id="graceful_stop_after_force"),
        param(REQUEUED, [*CLAIM, sleeping(9), STOP], PLAIN, "stopped", 1, id="late_stop"),
        param(REQUEUED, [*CLAIM, sleeping(9), STOP], REJECTS_EARLIER_TOKENS, "queued", 1, id="rejected_token"),
        param([*STOPPED_AFTER_INPUT, (59, "user_input")], [sleeping(99)], PLAIN, "stopped", 0, id="input_soon_after"),
        param([*STOPPED_AFTER_INPUT, (61, "user_input")], [sleeping(99)], PLAIN, "queued", 1, id="input_long_after"),
        param([(5, "user_input")], [*CLAIM, sleeping(9)], PLAIN, "active", 0, id="input_while_active"),
        param([(301, "expire_lease")], [*CLAIM, sleeping(400)], PLAIN, "stopped", 0, id="lease_expired"),
        param([(601, "expire_lease")], [ACK, sleeping(700)], PLAIN, "stopped", 0, id="never_claimed"),
        param(requiring_action(Call("a")), [*CLAIM, STOP], REQUEUES_UNFINISHED, "queued", 1, id="unfinished"),
        param([], [*CLAIM, STOP], REQUEUES_UNFINISHED, "stopped", 0, id="finished"),
        param(
            [(0.5, "expire_tokens", 99)],
            [*CLAIM, sleeping(1), HEARTBEAT],
            Variant(stops_before_token_expiry=True),
            "stopping",
            0,
            id="token_about_to_expire",
        ),
        param(failing("ack", "reset"), [ACK], PLAIN, "queued", 0, id="fault_not_applied"),
        param(failing("ack", "reset", 1, True), [ACK], PLAIN, "starting", 0, id="fault_applied"),
    ],
)
def test_state_of_the_item(steps: list[Step], actions: list[Step], variant: Variant, state: str, delivery: int) -> None:
    trace = performed(actions, steps, variant=variant)

    assert (trace.api.item.state, trace.api.item.delivery) == (state, delivery)


@pytest.mark.parametrize("actions, at", [(CLAIM, 299), ([ACK], 599), ([POLL], 700)])
def test_lease_cannot_expire_early(actions: list[Step], at: float) -> None:
    with pytest.raises(Exception) as raised:
        performed([*actions, sleeping(800)], [(at, "expire_lease")])

    assert raised.group_contains(Disabled)


def test_blocked_event_loop_delays_the_steps_that_follow() -> None:
    trace = run([(1, "block_event_loop", 50)], until=2)

    assert trace.cancelled_at["a"] == about(52)


def test_clock_does_not_advance_while_a_thread_works() -> None:
    class Blocking(Scripted):
        async def block(self) -> None:
            await anyio.to_thread.run_sync(time.sleep, 0.05)

    trace = run(worker=partial(Blocking, [("block",), POLL]))

    assert trace.times("poll") == [0]


@pytest.mark.parametrize("at, stamped", [(1, "2026-01-01T00:00:01Z"), (1.5, "2026-01-01T00:00:01.500000Z")])
def test_times_are_written_without_a_zero_fraction(at: float, stamped: str) -> None:
    assert timestamp(at) == stamped
    assert parse_time(stamped).microsecond == at % 1 * 1e6
