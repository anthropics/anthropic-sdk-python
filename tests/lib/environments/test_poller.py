from __future__ import annotations

import json
import socket
import logging
from typing import Any
from typing_extensions import override

import pytest
from pytest import param
from opentelemetry import trace as otel
from opentelemetry.trace import SpanKind, StatusCode
from opentelemetry.sdk.trace import Span, SpanProcessor

from anthropic import Anthropic, AsyncAnthropic, BadRequestError, AuthenticationError

from ._schedules import run_poller
from ._fake_work_api import SESSION, ENVIRONMENT, ENVIRONMENT_KEY, Fault, FakeApi
from ...test_open_telemetry import TRACING_FAILURES, failing_tracing
from ..tools._fake_sessions_api import Step
from ..tools.test_open_telemetry import Spans, span_id, parent_id, attributes
from ..tools.test_session_runner import about

pytestmark = pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])

WORK_SPAN = "anthropic.environment.work"
NO_CLIENT_RETRIES = {"max_retries": 0}


def failing(_item: object) -> None:
    raise RuntimeError("the loop body failed")


def test_items_are_acked_and_then_yielded_in_order(sync: bool) -> None:
    trace = run_poller(sync=sync, items=["one", "two"], drain=True, auto_stop=False)

    assert trace.yielded == ["one", "two"]
    assert trace.kinds() == ["poll", "ack", "poll", "ack", "poll"]


def test_yielded_item_has_the_secret_of_the_poll(sync: bool) -> None:
    trace = run_poller([(0, "set_secret", "the secret")], sync=sync, drain=True)

    assert [item.secret for item in trace.items] == ["the secret"]


@pytest.mark.parametrize("jitter, times", [(0, [0, 1.1, 2.2]), (1, [0, 3.1, 6.2])])
def test_empty_poll_is_repeated_after_1_to_3_seconds(sync: bool, jitter: float, times: list[float]) -> None:
    trace = run_poller(sync=sync, items=[], jitter=jitter)

    assert trace.times("poll")[:3] == about(times)


@pytest.mark.parametrize("fault", ["reset", "html", 408, 409, 429, 500])
def test_failed_poll_is_repeated_with_backoff(sync: bool, fault: Fault) -> None:
    steps: list[Step] = [(0, "fail", "a", "poll", fault, 7)]

    trace = run_poller(steps, sync=sync, until=200, jitter=0, client_options=NO_CLIENT_RETRIES)

    assert trace.times("poll")[:8] == about([0, 2, 6, 14, 30, 62, 122, 182])
    assert trace.yielded == [SESSION]


@pytest.mark.parametrize(
    "items, times", [param([], [0, 3, 6.1, 9.1], id="empty_poll"), param([SESSION], [0, 3, 3, 6], id="item")]
)
def test_poll_backoff_starts_over_after_a_response(sync: bool, items: list[str], times: list[float]) -> None:
    steps: list[Step] = [(0, "fail", "a", "poll", fault) for fault in (500, None, 500)]

    trace = run_poller(steps, sync=sync, items=items, client_options=NO_CLIENT_RETRIES)

    assert trace.times("poll")[:4] == about(times)


@pytest.mark.parametrize(
    "fault, error, kinds",
    [
        param(("poll", 401), AuthenticationError, ["poll"], id="refused"),
        param(("poll", 400), BadRequestError, ["poll"], id="bad_request"),
        param(("poll", "bug"), ZeroDivisionError, ["poll"], id="not_an_api_failure"),
        param(("ack", "bug"), ZeroDivisionError, ["poll", "ack"], id="ack_is_not_an_api_failure"),
    ],
)
def test_poll_that_cannot_succeed_raises(sync: bool, fault: Step, error: type[Exception], kinds: list[str]) -> None:
    trace = run_poller([(0, "fail", "a", *fault)], sync=sync)

    assert isinstance(trace.errors["a"], error)
    assert trace.kinds() == kinds


@pytest.mark.parametrize(
    "options, params",
    [
        param({}, {"block_ms": "999"}, id="defaults"),
        param({"block_ms": None}, {}, id="no_block"),
        param({"block_ms": 5, "reclaim_older_than_ms": 7}, {"block_ms": "5", "reclaim_older_than_ms": "7"}, id="given"),
    ],
)
def test_poll_has_the_given_parameters(sync: bool, options: dict[str, Any], params: dict[str, str]) -> None:
    trace = run_poller(sync=sync, items=[], drain=True, **options)

    assert dict(trace.requests[0].http.url.params) == params


def test_poll_names_the_given_worker(sync: bool) -> None:
    trace = run_poller(sync=sync, items=[], drain=True, worker_id="worker_7")

    assert trace.requests[0].http.headers["anthropic-worker-id"] == "worker_7"


def test_each_poller_has_a_worker_id_of_its_own_by_default(sync: bool) -> None:
    first = run_poller(sync=sync, items=[], until=5)
    second = run_poller(sync=sync, items=[], until=5)

    (first_id,) = {request.http.headers["anthropic-worker-id"] for request in first.requests}
    (second_id,) = {request.http.headers["anthropic-worker-id"] for request in second.requests}
    assert first_id != second_id
    assert first_id.startswith(socket.gethostname())


def test_idle_poller_logs_once_and_then_every_5_minutes(sync: bool, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="anthropic.lib.environments")

    run_poller([(400, "enqueue", "one")], sync=sync, items=[], until=500)

    idle = [message.split(";")[0] for message in caplog.messages if "idle" in message]
    assert idle == ["idle", f"still polling environment_id={ENVIRONMENT}", "idle"]


@pytest.mark.parametrize("fault", ["reset", "hang", "html", 400, 401, 403, 404, 409, 429, 503])
@pytest.mark.parametrize("applied", [False, True])
def test_item_whose_ack_fails_is_not_yielded_or_stopped(sync: bool, fault: Fault, applied: bool) -> None:
    steps: list[Step] = [(0, "fail", "a", "ack", fault, 99, applied)]

    trace = run_poller(steps, sync=sync, drain=True, client_options=NO_CLIENT_RETRIES)

    assert trace.yielded == []
    assert trace.kinds()[:3] == ["poll", "ack", "poll"]
    assert "stop" not in trace.kinds()
    assert trace.errors == {}


def test_polls_back_off_while_acks_fail(sync: bool) -> None:
    steps: list[Step] = [(0, "fail", "a", "ack", 503, 3)]

    trace = run_poller(steps, sync=sync, items=["one", "two"], drain=True, client_options=NO_CLIENT_RETRIES)

    assert trace.times("poll")[:4] == about([0, 3, 8, 17])


def test_item_that_is_not_for_a_session_is_yielded(sync: bool) -> None:
    spans = Spans()
    steps: list[Step] = [(0, "enqueue", SESSION, {"type": "a_future_type"})]

    trace = run_poller(steps, sync=sync, drain=True, client_options=traced(spans))

    assert trace.yielded == [SESSION]
    assert "anthropic.session.id" not in attributes(spans.one(WORK_SPAN))


def test_item_without_data_is_yielded(sync: bool) -> None:
    def without_data(api: FakeApi) -> list[Step]:
        api.item.data = None
        return []

    trace = run_poller([(0, without_data)], sync=sync, drain=True)

    assert trace.yielded == [SESSION]
    assert trace.errors == {}


def test_ack_that_gets_no_response_times_out_after_30_seconds(sync: bool) -> None:
    trace = run_poller([(0, "fail", "a", "ack", "hang")], sync=sync, drain=True)

    assert trace.of("ack")[0].responded_at == about(30)


def test_item_is_force_stopped_after_the_loop_body(sync: bool) -> None:
    trace = run_poller(sync=sync, drain=True, body_seconds=7)

    (stop,) = trace.of("stop")
    assert json.loads(stop.http.content) == {"force": True}
    assert stop.at == about(7)
    assert trace.kinds() == ["poll", "ack", "stop", "poll"]


@pytest.mark.parametrize(
    "options, state",
    [
        param({"body": failing}, "stopped", id="body_raises"),
        param({"body_seconds": 9, "until": 5}, "stopped", id="cancelled"),
        param({"drain": True, "auto_stop": False}, "starting", id="next_item_without_auto_stop"),
        param({"body": failing, "auto_stop": False}, "starting", id="body_raises_without_auto_stop"),
    ],
)
def test_item_is_stopped_when_the_loop_exits_unless_auto_stop_is_off(
    sync: bool, options: dict[str, Any], state: str
) -> None:
    trace = run_poller(sync=sync, **options)

    assert trace.api.item.state == state


@pytest.mark.parametrize("fault", ["reset", "hang", "html", 429, 503])
def test_failed_stop_is_repeated(sync: bool, fault: Fault) -> None:
    steps: list[Step] = [(0, "fail", "a", "stop", fault, 3)]

    trace = run_poller(steps, sync=sync, drain=True, client_options=NO_CLIENT_RETRIES)

    assert trace.api.item.state == "stopped"


def test_stop_that_gets_no_response_times_out_after_10_seconds(sync: bool) -> None:
    trace = run_poller([(0, "fail", "a", "stop", "hang")], sync=sync, drain=True)

    assert trace.of("stop")[0].responded_at == about(10)


@pytest.mark.parametrize("fault", ["reset", "hang", 401, 403, 503, "bug"])
def test_polling_continues_after_a_stop_that_never_succeeds(sync: bool, fault: Fault) -> None:
    trace = run_poller([(0, "fail", "a", "stop", fault, 99)], sync=sync, items=["one", "two"], until=90)

    assert trace.yielded == ["one", "two"]


@pytest.mark.parametrize("fault, logged", [(409, False), (403, True)])
def test_stop_that_gets_a_409_is_not_logged(
    sync: bool, fault: Fault, logged: bool, caplog: pytest.LogCaptureFixture
) -> None:
    run_poller([(0, "fail", "a", "stop", fault, 99)], sync=sync, until=90)

    assert ("stop failed" in caplog.text) == logged


@pytest.mark.parametrize(
    "steps, credential",
    [
        param([], "token_0", id="token"),
        param([(0, "set_secret", None)], ENVIRONMENT_KEY, id="no_secret"),
        param([(0, "set_secret", "not a token")], ENVIRONMENT_KEY, id="no_token"),
    ],
)
def test_stop_has_the_token_of_the_item_and_everything_else_the_environment_key(
    sync: bool, steps: list[Step], credential: str
) -> None:
    trace = run_poller(steps, sync=sync, drain=True)

    assert [request.credential for request in trace.requests] == [*[ENVIRONMENT_KEY] * 2, credential, ENVIRONMENT_KEY]


def test_stop_with_an_expired_token_is_repeated_without_force_with_the_environment_key(
    sync: bool, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)

    trace = run_poller([(3, "expire_tokens")], sync=sync, drain=True, body_seconds=7)

    assert [(stop.credential, stop.status) for stop in trace.of("stop")] == [("token_0", 401), (ENVIRONMENT_KEY, 200)]
    assert trace.api.item.state == "stopping"
    assert "token_0" not in caplog.text


@pytest.mark.parametrize("fault", ["reset", 403, 404, 503])
def test_stop_is_not_repeated_with_the_environment_key_after_another_failure(sync: bool, fault: Fault) -> None:
    trace = run_poller([(0, "fail", "a", "stop", fault, 99)], sync=sync, drain=True)

    assert {stop.credential for stop in trace.of("stop")} == {"token_0"}


def test_every_request_has_the_extra_headers_and_the_stop_names_the_poller_as_its_helper(sync: bool) -> None:
    trace = run_poller(sync=sync, drain=True, extra_headers={"x-trace-id": "trace"})

    assert trace.kinds() == ["poll", "ack", "stop", "poll"]
    assert {request.http.headers["x-trace-id"] for request in trace.requests} == {"trace"}
    assert trace.of("stop")[0].http.headers["x-stainless-helper"] == "environments-work-poller"


def test_client_keeps_its_own_retries(sync: bool) -> None:
    steps: list[Step] = [(1, "fail", "a", "poll", 500)]

    trace = run_poller(steps, sync=sync, body_seconds=2, until=4, client_options={"max_retries": 1})

    _, failed_at, retried_at = trace.times("poll")
    assert retried_at - failed_at < 1


def test_poller_and_worker_methods_are_only_on_the_async_client(sync: bool) -> None:
    client = Anthropic(api_key="key") if sync else AsyncAnthropic(api_key="key")

    work = client.beta.environments.work

    assert (hasattr(work, "poller"), hasattr(work, "worker")) == (not sync, not sync)


class StartAttributes(SpanProcessor):
    """Keeps the attributes that each span starts with, which is all that a sampler is given."""

    def __init__(self) -> None:
        self.started: dict[str, dict[str, Any]] = {}

    @override
    def on_start(self, span: Span, parent_context: object = None) -> None:
        self.started[span.name] = attributes(span)


def traced(spans: Spans) -> dict[str, Any]:
    return {"open_telemetry": spans.option()}


def test_each_item_has_a_span_that_starts_with_its_ids(sync: bool) -> None:
    spans, at_start = Spans(), StartAttributes()
    spans.provider.add_span_processor(at_start)

    run_poller(sync=sync, items=["one", "two"], drain=True, client_options=traced(spans))

    first, second = spans.named(WORK_SPAN)
    assert attributes(first) == {
        "gen_ai.provider.name": "anthropic",
        "anthropic.environment.id": ENVIRONMENT,
        "anthropic.environment.work.id": "one",
        "anthropic.session.id": "one",
    }
    assert at_start.started[WORK_SPAN] == attributes(second)
    assert (first.kind, first.parent) == (SpanKind.INTERNAL, None)


def test_span_is_open_but_not_current_in_the_loop_body(sync: bool) -> None:
    spans = Spans()
    seen: list[tuple[int, int]] = []

    def body(_item: object) -> None:
        seen.append((span_id(otel.get_current_span()), len(spans.named(WORK_SPAN))))

    with spans.provider.get_tracer("app").start_as_current_span("app") as app:
        run_poller(sync=sync, items=["one", "two"], drain=True, body=body, client_options=traced(spans))

    assert seen == [(span_id(app), 0), (span_id(app), 1)]
    assert [parent_id(span) for span in spans.named(WORK_SPAN)] == [span_id(app)] * 2


@pytest.mark.parametrize("request_kind", ["ack", "stop"])
def test_requests_for_an_item_are_in_its_span_and_polls_are_not(sync: bool, request_kind: str) -> None:
    spans = Spans()

    run_poller(sync=sync, items=["one", "two"], drain=True, client_options=traced(spans))

    parents = [parent_id(span) for span in spans.named(f"anthropic.environments.work.{request_kind}")]
    assert parents == [span_id(span) for span in spans.named(WORK_SPAN)]
    assert [span.parent for span in spans.named("anthropic.environments.work.poll")] == [None] * 3


@pytest.mark.parametrize(
    "steps, options, status, error_type",
    [
        param([], {"drain": True}, StatusCode.OK, None, id="next_item"),
        param([], {"body": failing, "auto_stop": False}, StatusCode.OK, None, id="loop_exited"),
        param([(0, "fail", "a", "ack", 404)], {"drain": True}, StatusCode.ERROR, "error", id="ack_refused"),
        param([(0, "fail", "a", "ack", "bug")], {}, StatusCode.ERROR, "client_error", id="ack_raises"),
        param([(0, "fail", "a", "ack", "hang")], {"until": 5}, StatusCode.UNSET, None, id="cancelled_during_the_ack"),
        param([(0, "fail", "a", "stop", 403)], {"drain": True}, StatusCode.ERROR, "error", id="stop_refused"),
        param([(0, "fail", "a", "stop", 409)], {"drain": True}, StatusCode.OK, None, id="already_stopped"),
        param([(0, "fail", "a", "stop", 401)], {"drain": True}, StatusCode.OK, None, id="fallback_succeeds"),
        param(
            [(0, "fail", "a", "stop", 401), (0, "fail", "a", "stop", 403)],
            {"drain": True},
            StatusCode.ERROR,
            "error",
            id="fallback_refused",
        ),
    ],
)
def test_span_status_matches_how_the_item_ended(
    sync: bool, steps: list[Step], options: dict[str, Any], status: StatusCode, error_type: str | None
) -> None:
    spans = Spans()

    run_poller(steps, sync=sync, client_options=traced(spans), **options)

    span = spans.one(WORK_SPAN)
    assert (span.status.status_code, attributes(span).get("error.type")) == (status, error_type)


@TRACING_FAILURES
def test_tracing_that_fails_does_not_change_the_requests(sync: bool, failure: str) -> None:
    options = {"open_telemetry": failing_tracing(failure)}

    trace = run_poller(sync=sync, items=["one", "two"], drain=True, client_options=options)

    assert trace.kinds() == ["poll", "ack", "stop", "poll", "ack", "stop", "poll"]
