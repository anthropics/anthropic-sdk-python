from __future__ import annotations

import json
import math
import logging
import itertools
from random import Random
from typing import Any
from functools import partial
from contextlib import suppress
from collections.abc import Iterator

import anyio
import pytest
from pytest import param
from hypothesis import note, given, settings, strategies as st

from anthropic import APIError, AsyncAnthropic

from ._schedules import run
from ._fake_work_api import (
    SESSION,
    ENVIRONMENT,
    ENVIRONMENT_KEY,
    Trace,
    FakeApi,
    Request,
    Variant,
    secret_of,
)
from ..tools._fake_sessions_api import PRIMARY, Call, Step, Tool, requiring_action
from ..tools.test_session_runner_properties import quick

WORKERS = ("a", "b")
RECOVERY_TIME = 400.0
"""Long enough after the last fault for every call and backoff to finish."""

INTERVAL, REQUEST_TIMEOUT, CLAIM_TIMEOUT, STOP_TIMEOUT, SLACK = 30.0, 30.0, 300.0, 60.0, 0.1


@pytest.fixture(autouse=True, scope="module")
def without_logs() -> Iterator[None]:
    logging.disable()
    yield
    logging.disable(logging.NOTSET)


# A schedule fills in the calls of `emit_calls`.
PROGRESS: list[Step] = [("message",), ("emit_calls",), ("require_action",), ("process_input",), ("end_turn",)]
UNUSUAL_ACTIONS: list[Step] = [
    ("stop_from_outside", True),
    ("stop_from_outside", False),
    ("user_input",),
    ("expire_lease",),
    ("interrupt",),
    ("close_stream",),
]
WORK_FAULTS: list[Step] = [
    *itertools.product(["ack", "heartbeat", "heartbeat", "stop"], ["reset", "hang", 503], [1, 2, 5], [False, True]),
    *itertools.product(["ack", "heartbeat", "stop"], [401, 409, 429], [1, 4]),
    *itertools.product(["poll"], ["reset", 503, 429], [1, 3], [False, True]),
]
FAULTS: list[Step] = [
    *(("fail", worker, *fault) for worker in WORKERS for fault in WORK_FAULTS),
    *itertools.product(["fail"], WORKERS, ["get", "list", "send", "stream"], ["reset", 503], [3]),
    *itertools.product(["disconnect"], WORKERS, [20, 100, 400] * 8),
]
RARE: list[Step] = [
    *itertools.product(["cancel"], WORKERS),
    *itertools.product(["block_event_loop"], [40, 400]),
    *itertools.product(["expire_tokens"], [0, 200]),
    *itertools.product(["fail"], WORKERS, ["heartbeat", "get", "list"], [403]),
    ("terminate",),
    ("delete",),
]

variants = st.builds(
    Variant,
    ttl=st.sampled_from([300, 300, 60, 20]),
    # Slow polls keep long schedules fast.
    empty_poll_seconds=st.just(12),
    issues_tokens=st.sampled_from([True, True, False]),
    accepts_earlier_heartbeat=st.booleans(),
    rejects_earlier_tokens=st.booleans(),
    poll_claims=st.sampled_from([False, False, True]),
    stops_before_token_expiry=st.booleans(),
    requeues_unfinished=st.booleans(),
).filter(lambda variant: variant.rejects_earlier_tokens or not variant.poll_claims)


def schedule(data: st.DataObject, kinds: list[list[Step]], gaps: list[float]) -> list[Step]:
    def candidates(api: FakeApi) -> Iterator[Step]:
        random = Random(f"{data.draw(st.integers(0, 999))} {len(api.trace.steps)}")
        kind = random.choice(kinds)
        for name, *args in random.sample(kind, len(kind)):
            if name == "emit_calls":
                batch = range(len(api.session.calls), len(api.session.calls) + random.randint(1, 3))
                args = [Call(f"call_{n}", seconds=random.choice([0, 3, 40, 140])) for n in batch]
            yield name, *args

    first = [0.0] * data.draw(st.integers(0, 6))
    live = itertools.accumulate(data.draw(st.lists(st.sampled_from(gaps), min_size=15, max_size=30)))
    return [(at, candidates) for at in [*first, *live]]


class ItemRun:
    def __init__(self, trace: Trace, poll: Request, requests: list[Request], ended_at: float) -> None:
        self.trace, self.worker, self.poll, self.requests, self.ended_at = trace, poll.client, poll, requests, ended_at
        self.cancelled_at = trace.cancelled_at.get(self.worker, math.inf)
        self.heartbeats, self.stops = self.of("heartbeat"), self.of("stop")
        self.session_requests = self.of("get", "list", "send", "stream")
        self.starts = [(at, id) for at, worker, id in trace.starts if worker == self.worker and poll.at < at < ended_at]

    def of(self, *kinds: str) -> list[Request]:
        return [request for request in self.requests if request.kind in kinds]

    def outcome(self, heartbeat: Request) -> str:
        if heartbeat.status == 200 and heartbeat.body["lease_extended"]:
            return "extended"
        if heartbeat.status == 200:
            return heartbeat.body["state"]
        return "lost" if heartbeat.status in (401, 403, 412) else "unknown"

    def first_at(self, *outcomes: str) -> float:
        times = [heartbeat.responded_at for heartbeat in self.heartbeats if self.outcome(heartbeat) in outcomes]
        return min(times, default=math.inf)

    def expires_at(self, now: float) -> float:
        extensions = [b for b in self.heartbeats if self.outcome(b) == "extended" and b.responded_at <= now]
        if not extensions:
            return self.heartbeats[0].at + CLAIM_TIMEOUT
        return extensions[-1].at + extensions[-1].body["ttl_seconds"]

    def next_heartbeat_due_at(self, heartbeat: Request) -> float:
        if heartbeat.status == 200:
            return max(heartbeat.at + min(heartbeat.body["ttl_seconds"] / 2, INTERVAL), heartbeat.responded_at)
        return heartbeat.responded_at + INTERVAL

    def blocked_until(self, now: float) -> float:
        return max((end for start, end in self.trace.blocked if start <= now), default=0)

    def violations(self) -> Iterator[str]:
        yield from self.wrong_credentials()
        if not any(ack.status == 200 for ack in self.of("ack")):
            if self.heartbeats or self.session_requests or self.starts or self.stops:
                yield "used an item without an ack"
            return
        if not self.heartbeats:
            if self.session_requests or self.starts:
                yield "used an item without a heartbeat"
            if self.ended_at < self.cancelled_at:
                yield "sent no heartbeat for an acked item"
            return
        yield from self.work_without_lease()
        yield from self.wrong_heartbeats()
        yield from self.wrong_stops() if self.stops else self.missing_stop()

    def wrong_credentials(self) -> Iterator[str]:
        tokens = [token for token in self.trace.api.tokens if secret_of(token) == self.poll.body["secret"]]
        for request in self.requests:
            expected = tokens[0] if tokens and request.kind != "ack" else ENVIRONMENT_KEY
            if request.credential != expected:
                yield f"wrong credential for {request.kind}"

    def work_without_lease(self) -> Iterator[str]:
        claimed_at = self.first_at("extended")
        if any(request.at < claimed_at for request in self.session_requests):
            yield "used the session before the claim"
        lease_ended_at = min(self.first_at("lost", "stopping", "stopped"), self.cancelled_at)
        for at, id in self.starts:
            if at < claimed_at:
                yield f"ran {id} before the claim"
            if at > lease_ended_at + SLACK:
                yield f"ran {id} after the lease ended"
            if at > max(self.expires_at(at), self.blocked_until(at)) + REQUEST_TIMEOUT + SLACK:
                yield f"ran {id} after the lease expired"

    def wrong_heartbeats(self) -> Iterator[str]:
        if self.heartbeats[-1].at >= self.first_at("lost", "stopping", "stopped"):
            yield "sent a heartbeat after the lease ended"
        done_at = self.stops[0].at if self.stops else self.ended_at
        for heartbeat, next_at in zip(self.heartbeats, [*(b.at for b in self.heartbeats[1:]), done_at], strict=True):
            due_at = self.next_heartbeat_due_at(heartbeat)
            lease_ended_at = self.first_at("lost", "stopping", "stopped")
            not_due_after = min(lease_ended_at, self.cancelled_at, self.expires_at(due_at))
            if next_at > max(due_at, self.blocked_until(next_at)) + SLACK and not_due_after > due_at:
                yield f"no heartbeat at {due_at:.1f}"

    def wrong_stops(self) -> Iterator[str]:
        first, last = self.stops[0], self.stops[-1]
        if self.heartbeats[-1].at > first.at:
            yield "sent a heartbeat after the stop"
        if first.at >= self.first_at("lost"):
            yield "stopped an item that it does not hold"
        lost_at = max(self.expires_at(first.at), self.blocked_until(first.at)) + REQUEST_TIMEOUT + SLACK
        if min(first.at, self.cancelled_at, self.first_at("stopping", "stopped")) > lost_at:
            yield "stopped after the lease expired"
        if not all(json.loads(stop.http.content) == {"force": True} for stop in self.stops):
            yield "stopped without force"
        if last.at > max(first.at + STOP_TIMEOUT, self.blocked_until(last.at)) + SLACK:
            yield "stopped too late"
        stopped_retrying = last.status in ("reset", "hang", 409, 429, 503) and len(self.stops) < 6
        if stopped_retrying and self.ended_at < first.at + STOP_TIMEOUT - SLACK:
            yield "stopped retrying the stop"

    def missing_stop(self) -> Iterator[str]:
        if self.outcome(self.heartbeats[-1]) == "lost":
            return
        # Heartbeats end with a cancel, and the lease can then expire while a result is still being posted.
        could_extend = self.heartbeats[-1].status == 200 and self.ended_at < self.cancelled_at
        if could_extend or self.ended_at < self.expires_at(self.ended_at) - SLACK:
            yield "neither stopped the item nor lost the lease"


def item_runs(trace: Trace, worker: str) -> Iterator[ItemRun]:
    requests = trace.of(client=worker)
    polls = [index for index, request in enumerate(requests) if request.kind == "poll"]
    for start, end in itertools.pairwise([*polls, len(requests)]):
        if requests[start].status == 200 and requests[start].body:
            ended_at = requests[end].at if end < len(requests) else trace.exited[worker]
            yield ItemRun(trace, requests[start], requests[start + 1 : end], ended_at)


def violations(trace: Trace) -> list[str]:
    found = [f"{worker} raised {error!r}" for worker, error in trace.errors.items()]
    for worker in trace.exited:
        for item_run in item_runs(trace, worker):
            found += [f"{worker}, polled at {item_run.poll.at:.1f}: {violation}" for violation in item_run.violations()]

    extensions = [r for r in trace.of("heartbeat") if r.body and r.body.get("lease_extended")]
    for delivery in {extension.delivery for extension in extensions}:
        if len({extension.client for extension in extensions if extension.delivery == delivery}) > 1:
            found.append(f"two workers held delivery {delivery}")
    return found


def unfinished(api: FakeApi, workers: tuple[str, ...]) -> list[str]:
    found: list[str] = []
    for worker in set(workers) - set(api.trace.cancelled_at):
        latest = api.trace.of("poll", "heartbeat", client=worker)[-1]
        if latest.at < api.now() - INTERVAL - SLACK:
            found.append(f"{worker} neither polls nor holds the item")
        if latest.kind == "poll" and api.item.state == "queued" and api.item.in_queue:
            found.append(f"{worker} did not poll the queued item")
        batch = api.session.threads[PRIMARY].batch if api.session.waits_for_result() else []
        tool_is_running = any(id not in api.session.trace.tool_ends for _, id in api.trace.started)
        if (
            latest.kind == "heartbeat"
            and not tool_is_running
            and not all(api.session.calls[id].results for id in batch)
        ):
            found.append(f"{worker} did not post results for the calls")
    return found


def run_and_check(steps: list[Step], workers: tuple[str, ...] = WORKERS, **options: Any) -> tuple[Trace, list[str]]:
    end = max((step[0] for step in steps), default=0)
    found: list[str] = []

    def look(api: FakeApi) -> list[Step]:
        found.extend(unfinished(api, workers))
        return []

    steps = [*steps, (end + 1, "clear_faults"), (end + RECOVERY_TIME - 1, look)]
    trace = run(steps, until=end + RECOVERY_TIME, workers=workers, skip_disabled=True, **options)
    return trace, [*found, *violations(trace)]


@settings(quick, max_examples=150)
@given(
    data=st.data(),
    variant=variants,
    max_idle=st.sampled_from([20, 20, 3, None]),
    latency=st.sampled_from([0, 0.5, 2]),
    jitter=st.sampled_from([0, 0.5, 1]),
)
def test_oracle_finds_no_violation_in_any_schedule_of_actions_and_faults(data: st.DataObject, **options: Any) -> None:
    steps = schedule(
        data, [*[PROGRESS] * 12, *[UNUSUAL_ACTIONS] * 6, *[FAULTS] * 8, RARE], [*[0.25, 1, 5, 20] * 3, 61, 330]
    )

    trace, found = run_and_check(steps, **options)

    note(f"steps={trace.steps}")
    assert found == []


class Scripted:
    def __init__(self, actions: list[Step], client: AsyncAnthropic, *, tools: list[Tool], **_options: Any) -> None:
        self.actions, self.tool, self.sleep = actions, tools[0], anyio.sleep
        self.polling = client.with_options(auth_token=ENVIRONMENT_KEY, max_retries=0).beta
        self.item = client.with_options(auth_token="token_0", max_retries=0).beta
        self.last_heartbeat = "NO_HEARTBEAT"

    async def run(self) -> None:
        for action, *args in self.actions:
            with suppress(APIError):
                await getattr(self, action)(*args)

    async def poll(self) -> None:
        await self.polling.environments.work.poll(ENVIRONMENT)

    async def ack(self) -> None:
        await self.polling.environments.work.ack(SESSION, environment_id=ENVIRONMENT)

    async def heartbeat(self, expected: str | None = None) -> None:
        response = await self.item.environments.work.heartbeat(
            SESSION, environment_id=ENVIRONMENT, expected_last_heartbeat=expected or self.last_heartbeat
        )
        self.last_heartbeat = response.last_heartbeat

    async def heartbeat_unconditionally(self) -> None:
        await self.item.environments.work.heartbeat(SESSION, environment_id=ENVIRONMENT)

    async def stop(self, force: bool = True) -> None:
        await self.item.environments.work.stop(SESSION, environment_id=ENVIRONMENT, force=force)

    async def read(self) -> None:
        await self.item.sessions.retrieve(SESSION)

    async def read_with_key(self) -> None:
        await self.polling.sessions.retrieve(SESSION)

    async def call(self) -> None:
        await self.tool.call({"id": "a", "seconds": 0, "output": "ok"})

    async def fail(self) -> None:
        raise RuntimeError


POLL, ACK, HEARTBEAT, STOP, READ, CALL = ("poll",), ("ack",), ("heartbeat",), ("stop",), ("read",), ("call",)
CLAIM = [POLL, ACK, HEARTBEAT]
SLEEP_FOREVER = ("sleep", math.inf)
REQUEUED: list[Step] = [(5, "stop_from_outside", True), (5, "message")]


def failing(kind: str, *fault: object, after: int = 0) -> list[Step]:
    return [(0, "fail", "a", kind, None, after), (0, "fail", "a", kind, *fault)]


def sleeping(seconds: float) -> Step:
    return ("sleep", seconds)


@pytest.mark.parametrize(
    "steps, actions, violation",
    [
        param([], [*CLAIM, ("read_with_key",)], "wrong credential for get"),
        param(failing("ack", "reset"), [POLL, ACK, STOP], "used an item without an ack"),
        param(failing("ack", "reset", 1, True), CLAIM, "used an item without an ack"),
        param([], [POLL, ACK, READ], "used an item without a heartbeat"),
        param([], [POLL, ACK], "sent no heartbeat for an acked item"),
        param([], [POLL, ACK, READ, HEARTBEAT], "used the session before the claim"),
        param([], [POLL, ACK, CALL, HEARTBEAT], "ran a before the claim"),
        param(
            [(5, "stop_from_outside")],
            [*CLAIM, sleeping(9), HEARTBEAT, sleeping(1), CALL],
            "ran a after the lease ended",
        ),
        param(
            failing("heartbeat", 403, after=1), [*CLAIM, HEARTBEAT, sleeping(1), CALL], "ran a after the lease ended"
        ),
        param(failing("heartbeat", 401), [*CLAIM, HEARTBEAT], "sent a heartbeat after the lease ended"),
        param([], [*CLAIM, sleeping(331), CALL], "ran a after the lease expired"),
        param(REQUEUED, [*CLAIM, sleeping(9), HEARTBEAT, HEARTBEAT], "sent a heartbeat after the lease ended"),
        param([], [*CLAIM, sleeping(31), HEARTBEAT], "no heartbeat at 30.0"),
        param(failing("heartbeat", 503), [*CLAIM, sleeping(31), HEARTBEAT], "no heartbeat at 30.0"),
        param(
            failing("heartbeat", "reset", 1, True, after=1),
            [*CLAIM, HEARTBEAT, HEARTBEAT, HEARTBEAT],
            "sent a heartbeat after the lease ended",
        ),
        param([], [*CLAIM, STOP, HEARTBEAT], "sent a heartbeat after the stop"),
        param(REQUEUED, [*CLAIM, sleeping(9), HEARTBEAT, STOP], "stopped an item that it does not hold"),
        param([], [*CLAIM, sleeping(331), STOP], "stopped after the lease expired"),
        param([], [*CLAIM, ("stop", False)], "stopped without force"),
        param(failing("stop", 503), [*CLAIM, STOP, sleeping(61), STOP], "stopped too late"),
        param(failing("stop", 503), [*CLAIM, STOP], "stopped retrying the stop"),
        param([], CLAIM, "neither stopped the item nor lost the lease"),
        param(
            failing("heartbeat", 503, after=1),
            [*CLAIM, READ, HEARTBEAT, sleeping(299)],
            "neither stopped the item nor lost the lease",
        ),
        param(
            failing("heartbeat", "reset", 1, True, after=1),
            [*CLAIM, HEARTBEAT, HEARTBEAT, STOP],
            "stopped an item that it does not hold",
        ),
        param([], [("fail",)], "a raised RuntimeError"),
        param([], [*CLAIM, SLEEP_FOREVER], "a neither polls nor holds the item"),
        param([], [sleeping(390), POLL, SLEEP_FOREVER], "a did not poll the queued item"),
        param(
            requiring_action(Call("a")), [sleeping(390), *CLAIM, SLEEP_FOREVER], "a did not post results for the calls"
        ),
    ],
)
def test_oracle_reports_a_wrong_action(steps: list[Step], actions: list[Step], violation: str) -> None:
    _, found = run_and_check(steps, workers=("a",), worker=partial(Scripted, actions))

    assert violation in "\n".join(found)


def test_oracle_reports_two_holders() -> None:
    _, found = run_and_check([], worker=partial(Scripted, [POLL, ("heartbeat_unconditionally",)]))

    assert "two workers held delivery 0" in found


@pytest.mark.parametrize(
    "steps, actions",
    [
        param([], [*CLAIM, READ, CALL, STOP], id="served"),
        param(failing("heartbeat", "reset", 1, True), [*CLAIM, HEARTBEAT], id="response_to_the_claim_lost"),
        param(REQUEUED, [*CLAIM, sleeping(9), HEARTBEAT], id="lost"),
        param(failing("ack", "reset"), [POLL, ACK], id="ack_failed"),
        param(failing("heartbeat", 503, after=1), [*CLAIM, READ, HEARTBEAT, STOP], id="unconfirmed"),
        param(failing("heartbeat", 403, after=1), [*CLAIM, HEARTBEAT], id="refused"),
        param([(5, "block_event_loop", 400)], [*CLAIM, sleeping(9), CALL, HEARTBEAT, STOP], id="event_loop_blocked"),
    ],
)
def test_oracle_accepts_right_actions(steps: list[Step], actions: list[Step]) -> None:
    trace = run(steps, worker=partial(Scripted, actions))

    assert violations(trace) == []


@settings(quick, max_examples=10)
@given(data=st.data())
def test_schedule_applies_only_actions_of_its_kinds_and_each_call_has_its_own_id(data: st.DataObject) -> None:
    trace = run(schedule(data, [PROGRESS], [1]), until=31, skip_disabled=True)

    assert {name for _, name, *_ in trace.steps} <= {name for name, *_ in PROGRESS} | {"cancel"}
    ids = [call.id for _, name, *calls in trace.steps if name == "emit_calls" for call in calls]
    assert len(ids) == len(set(ids))
