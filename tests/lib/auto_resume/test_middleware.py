from __future__ import annotations

from typing import Any, cast
from collections.abc import Iterator, AsyncIterator
from typing_extensions import get_args, override

import httpx2
import pytest

from anthropic import (
    CallNext,
    APIRequest,
    APIResponse,
    AsyncCallNext,
    AnthropicError,
    APIStatusError,
    AsyncAPIResponse,
    APIConnectionError,
    BetaAutoResumeContext,
    BetaAutoResumeMiddleware,
    BetaRefusalFallbackMiddleware,
)
from anthropic.types.beta import BetaRawContentBlockDelta

from .helpers import (
    JSON,
    LONG,
    USER,
    SEARCH,
    THINKING,
    CONTAINER,
    A,
    B,
    Reply,
    Caller,
    Server,
    Thread,
    done,
    dump,
    text,
    error,
    to_sse,
    timeout,
    token_of,
    assistant,
    block_events,
)
from ..streaming.helpers import to_async_iter


async def test_joins_text_cut_twice(caller: Caller) -> None:
    server = Server(
        timeout("T1", THINKING, LONG, cut=6),
        Reply("max_tokens", LONG, token="T2", cut=12, replayed=6),
        done(LONG, replayed=12),
    )
    seen: list[BetaAutoResumeContext] = []
    middleware = BetaAutoResumeMiddleware(should_resume=lambda c: not seen.append(c))
    message = await caller(server, middleware)
    assert dump(message.content) == [THINKING, LONG]
    assert server.resumes == [("T1", assistant(THINKING)), ("T2", assistant(THINKING))]
    assert [(c.message.id, c.request_id, token_of(c.message), c.message.usage.output_tokens) for c in seen] == [
        ("m1", "r1", "T1", 5),
        ("m2", "r2", "T2", 10),
    ]
    assert dump(seen[0].message.incomplete_content) == [{"type": "incomplete_text", "text": "Take t"}]
    assert (message.usage.input_tokens, message.usage.output_tokens) == (30, 15)
    assert len(message.usage.iterations or []) == 3
    assert all("auto-resume" in headers["x-stainless-helper"] for headers in server.headers)
    assert [c.resumes_taken for c in seen] == [{"server_timeout": 0}, {"server_timeout": 1, "max_tokens": 0}]
    if caller.streams:
        assert caller.shown_text() == LONG["text"]


async def test_stream_that_stays_cut_stops_its_last_block(streamer: Caller) -> None:
    server = Server(timeout("T1", LONG, cut=6), timeout(None, LONG, cut=12, replayed=6))
    await streamer(server)
    [stop] = [event for event in streamer.events if event.type == "content_block_stop"]
    assert stop.incomplete and stop.content_block.text == "Take three s"


async def test_should_resume_declines(caller: Caller) -> None:
    server = Server(timeout("T1", A, B, cut=5))
    message = await caller(server, BetaAutoResumeMiddleware(should_resume=lambda _: False))
    assert token_of(message) == "T1" and len(server.bodies) == 1


async def resume_once(context: BetaAutoResumeContext) -> bool:
    return not any(context.resumes_taken.values())


@pytest.mark.parametrize("mode", ["async-create", "async-stream"])
@pytest.mark.parametrize("threaded", [False, True])
async def test_async_client_awaits_should_resume(mode: str, threaded: bool) -> None:
    caller, server = Caller(mode), Server(timeout("T1"), timeout("T2"), done())
    middleware = BetaAutoResumeMiddleware(should_resume=lambda context: resume_once(context))
    message = await (Thread(caller, server, middleware).send(USER) if threaded else caller(server, middleware))
    assert len(server.bodies) == 2 and token_of(message) == "T2"


def test_sync_client_rejects_an_async_should_resume() -> None:
    middleware = BetaAutoResumeMiddleware(should_resume=resume_once)
    with pytest.raises(TypeError, match="`should_resume` is an async function"):
        Server().sync_client([middleware])
    with pytest.raises(TypeError, match="`should_resume` is an async function"):
        Server().sync_client([]).with_middleware(middleware)


@pytest.mark.parametrize("mode", ["create", "stream"])
async def test_sync_client_rejects_an_awaitable_from_should_resume(mode: str) -> None:
    server = Server(timeout("T1"), done())
    with pytest.raises(AnthropicError, match="`should_resume` returned an awaitable"):
        await Caller(mode)(server, BetaAutoResumeMiddleware(should_resume=lambda context: resume_once(context)))
    assert len(server.bodies) == 1


def test_usage_has_the_iterations_of_every_response() -> None:
    first, second, third = timeout("T1").message(1, "m"), timeout("T2").message(2, "other"), done().message(3, "other")
    first["usage"]["iterations"] = [{"type": "message"}, {"type": "message", "model": None}]
    fallback = {"type": "fallback_message", "model": "other"}
    second["usage"]["iterations"] = [{"type": "message", "model": None}, {"type": "message", "model": "m"}, fallback]
    third["usage"]["iterations"] = [fallback]
    client = Server(*(httpx2.Response(200, json=m) for m in (first, second, third))).sync_client(
        [BetaAutoResumeMiddleware(max_resumes=3)]
    )
    message = client.beta.messages.create(model="m", max_tokens=8000, messages=[cast(Any, USER)])
    models = [cast(Any, entry).model for entry in message.usage.iterations or []]
    assert models == ["m", "m", "m", "m", "other", "other"]


@pytest.mark.parametrize(
    "params, sent",
    [
        (
            {"messages": [{"role": "user", "content": [{"type": "tool_result", "tool_use_id": "a"}]}]},
            {"type": "enabled"},
        ),
        ({"messages": [USER, *assistant(SEARCH)]}, None),
        ({"resumption": {"type": "disabled"}}, {"type": "disabled"}),
    ],
    ids=["client-tool-result", "paused-turn", "opted-out"],
)
async def test_enables_resumption(params: JSON, sent: JSON | None) -> None:
    server = Server(done())
    await Caller("create")(server, **params)
    assert server.bodies[0].get("resumption") == sent


def test_other_endpoints_pass_through() -> None:
    server = Server(done(), httpx2.Response(200, json={"input_tokens": 1}))
    client = server.sync_client([BetaAutoResumeMiddleware(max_resumes=3)])
    client.messages.create(model="m", max_tokens=8000, messages=[{"role": "user", "content": "hi"}])
    client.beta.messages.count_tokens(model="m", messages=[{"role": "user", "content": "hi"}])
    assert all("resumption" not in body for body in server.bodies)


async def test_resume_keeps_the_skills_of_the_container(caller: Caller) -> None:
    server = Server(Reply("pause_turn", SEARCH, token="P", container=CONTAINER), done())
    await caller(server, container={"skills": []})
    assert server.bodies[1]["container"] == {"skills": [], "id": "c1"}


async def test_each_resume_has_the_retries_of_the_client(caller: Caller) -> None:
    server = Server(timeout("T1"), error(529), timeout("T2"), httpx2.ConnectError("x"), error(529), max_retries=1)
    with pytest.raises(APIStatusError):
        await caller(server)
    assert [headers["x-stainless-retry-count"] for headers in server.headers] == ["0", "0", "1", "0", "1"]


class DroppedBody(httpx2.SyncByteStream, httpx2.AsyncByteStream):
    def __init__(self, *events: JSON) -> None:
        self.content = to_sse(list(events)).encode()

    @override
    def __iter__(self) -> Iterator[bytes]:
        yield self.content
        raise httpx2.ReadError("dropped")

    @override
    async def __aiter__(self) -> AsyncIterator[bytes]:
        yield self.content
        raise httpx2.ReadError("dropped")


@pytest.mark.parametrize("earlier", [[], [timeout("T1")]], ids=["first", "resumed"])
async def test_dropped_stream(streamer: Caller, earlier: list[Reply]) -> None:
    server = Server(*earlier, httpx2.Response(200, stream=DroppedBody()))
    with pytest.raises(APIConnectionError):
        await streamer(server)


async def test_streams_dropped_after_message_stop(streamer: Caller) -> None:
    server = Server(*(httpx2.Response(200, stream=DroppedBody(*r.events(1, "m"))) for r in (timeout("T1"), done())))
    with pytest.raises(APIConnectionError):
        await streamer(server)
    assert streamer.events[-1].type == "message_stop"
    assert dump(streamer.events[-1].message.content) == [text("a"), text("end")]


async def test_thread_streams_dropped_after_message_stop(streamer: Caller) -> None:
    server = Server(*(httpx2.Response(200, stream=DroppedBody(*r.events(1, "m"))) for r in (timeout("T1"), done())))
    thread = Thread(streamer, server, BetaAutoResumeMiddleware(max_resumes=3))
    with pytest.raises(APIConnectionError):
        await thread.send(USER)
    assert dump(thread.helper.messages[-1]["content"]) == [text("a"), text("end")]


async def test_error_event_has_the_request_id_of_its_response(streamer: Caller) -> None:
    server = Server(timeout("T1"), [{"type": "error", "error": {"type": "overloaded_error", "message": "x"}}])
    with pytest.raises(APIStatusError) as raised:
        await streamer(server)
    assert (raised.value.type, raised.value.request_id) == ("overloaded_error", "r2")


@pytest.mark.parametrize("kind", ["api", "wrapped", "other"])
async def test_error_in_should_resume_is_raised_as_it_is(caller: Caller, kind: str) -> None:
    def should_resume(_: BetaAutoResumeContext) -> bool:
        error = APIConnectionError(message="mine", request=httpx2.Request("GET", "https://example.com"))
        if kind == "api":
            raise error
        raise ValueError("mine") from (error if kind == "wrapped" else None)

    with pytest.raises(APIConnectionError if kind == "api" else ValueError, match="mine"):
        await caller(Server(timeout("T1"), done()), BetaAutoResumeMiddleware(should_resume=should_resume))


async def test_error_in_async_should_resume_is_not_retried() -> None:
    async def should_resume(_: BetaAutoResumeContext) -> bool:
        raise APIConnectionError(message="mine", request=httpx2.Request("GET", "https://example.com"))

    server = Server(timeout("T1"), done())
    with pytest.raises(APIConnectionError, match="mine"):
        await Caller("async-create")(server, BetaAutoResumeMiddleware(should_resume=should_resume))


async def test_streamed_citations_go_back(streamer: Caller) -> None:
    citation = {"type": "char_location", "cited_text": "a"}
    events = timeout("T1").events(1, "m")
    events[2]["delta"] = {"type": "citations_delta", "citation": citation}
    server = Server(events, done())
    await streamer(server)
    assert server.resumes == [("T1", assistant({**text(""), "citations": [citation]}))]


def test_every_delta_type_is_applied() -> None:
    # tripwire: handle a new delta in MessageBuilder._apply_delta, then list it here
    variants = get_args(get_args(BetaRawContentBlockDelta)[0])
    assert {get_args(variant.__annotations__["type"])[0].removesuffix("_delta") for variant in variants} == {
        "text",
        "input_json",
        "citations",
        "thinking",
        "signature",
        "compaction",
    }


def test_closing_the_stream_closes_the_response() -> None:
    response = httpx2.Response(200, content=iter([b""]), headers={"content-type": "text/event-stream"})
    client = Server(response).sync_client([BetaAutoResumeMiddleware(max_resumes=3)])
    client.beta.messages.create(model="m", max_tokens=8000, messages=[cast(Any, USER)], stream=True).close()
    assert response.is_closed


async def test_closing_the_async_stream_closes_the_response() -> None:
    response = httpx2.Response(200, content=to_async_iter(iter([b""])), headers={"content-type": "text/event-stream"})
    client = Server(response).async_client([BetaAutoResumeMiddleware(max_resumes=3)])
    await (
        await client.beta.messages.create(model="m", max_tokens=8000, messages=[cast(Any, USER)], stream=True)
    ).close()
    assert response.is_closed


def test_should_resume_is_not_asked_after_the_stream_is_closed() -> None:
    middleware = BetaAutoResumeMiddleware(should_resume=lambda _: pytest.fail("asked"))
    client = Server(timeout("T1")).sync_client([middleware])
    stream = client.beta.messages.create(model="m", max_tokens=8000, messages=[cast(Any, USER)], stream=True)
    for _ in stream:
        stream.close()


async def test_should_resume_is_not_asked_after_the_async_stream_is_closed() -> None:
    middleware = BetaAutoResumeMiddleware(should_resume=lambda _: pytest.fail("asked"))
    client = Server(timeout("T1")).async_client([middleware])
    stream = await client.beta.messages.create(model="m", max_tokens=8000, messages=[cast(Any, USER)], stream=True)
    async for _ in stream:
        await stream.close()


def test_closing_the_stream_before_a_resume_ends_the_turn() -> None:
    server = Server(timeout("T1"), done())
    client = server.sync_client([BetaAutoResumeMiddleware(should_resume=lambda _: not stream.close())])
    with client.beta.messages.thread(model="m", max_tokens=8000).stream(cast(Any, USER)) as stream:
        stream.until_done()
    assert len(server.bodies) == 1


async def test_closing_the_async_stream_before_a_resume_ends_the_turn() -> None:
    async def body() -> AsyncIterator[bytes]:
        yield to_sse(timeout("T1").events(1, "m")).encode()
        await stream.close()

    server = Server(httpx2.Response(200, content=body()), done())
    client = server.async_client([BetaAutoResumeMiddleware(max_resumes=3)])
    async with client.beta.messages.thread(model="m", max_tokens=8000).stream(cast(Any, USER)) as stream:
        await stream.until_done()
    assert len(server.bodies) == 1


@pytest.mark.parametrize("status", [None, 400, 529])
def test_closing_the_stream_during_a_resume_ends_the_turn(status: int | None) -> None:
    def close_on_resume(request: APIRequest, call_next: CallNext) -> APIResponse[Any]:
        if server.bodies:
            stream.close()
        return call_next(request)

    server = Server(timeout("T1"), error(status) if status else timeout("T2"), done())
    client = server.sync_client([BetaAutoResumeMiddleware(max_resumes=3), close_on_resume])
    stream = client.beta.messages.create(model="m", max_tokens=8000, messages=[cast(Any, USER)], stream=True)
    list(stream)
    assert len(server.bodies) == 2


@pytest.mark.parametrize("status", [None, 400, 529])
async def test_closing_the_async_stream_during_a_resume_ends_the_turn(status: int | None) -> None:
    async def close_on_resume(request: APIRequest, call_next: AsyncCallNext) -> AsyncAPIResponse[Any]:
        if server.bodies:
            await stream.close()
        return await call_next(request)

    server = Server(timeout("T1"), error(status) if status else timeout("T2"), done())
    client = server.async_client([BetaAutoResumeMiddleware(max_resumes=3), close_on_resume])
    stream = await client.beta.messages.create(model="m", max_tokens=8000, messages=[cast(Any, USER)], stream=True)
    async for _ in stream:
        pass
    assert len(server.bodies) == 2


@pytest.mark.parametrize("block", [LONG, {"type": "fallback", "from": {"model": "m"}, "to": {"model": "other"}}])
async def test_block_replaces_an_incomplete_block_of_the_same_response(streamer: Caller, block: JSON) -> None:
    events = done(block).events(2, "m")
    events[1:1] = block_events(0, THINKING, [("pl", True), ("a", False)], incomplete=True)
    message = await streamer(Server(timeout("T1", text("a"), THINKING, cut=2), events))
    assert dump(message.content) == [text("a"), block]


async def test_incomplete_block_of_an_unknown_type_is_left_out(streamer: Caller) -> None:
    events = timeout("T1", LONG).events(1, "m")
    events[-2:-2] = block_events(1, {"type": "new"}, [], incomplete=True)
    middleware = BetaAutoResumeMiddleware(should_resume=lambda context: bool(context.message.incomplete_content))
    message = await streamer(Server(events), middleware)
    assert dump(message.content) == [LONG] and message.incomplete_content == []


def with_earlier_delta(reply: Reply, **fields: JSON) -> list[JSON]:
    events = reply.events(1, "m")
    usage = {"output_tokens": 1}
    events.insert(-2, {"type": "message_delta", "delta": {"stop_reason": None}, "usage": usage, **fields})
    return events


async def test_container_of_an_earlier_message_delta_is_sent(streamer: Caller) -> None:
    server = Server(with_earlier_delta(timeout("T1"), delta={"container": CONTAINER}), done())
    await streamer(server)
    assert server.bodies[1]["container"] == CONTAINER["id"]


async def test_earlier_message_delta_of_the_last_response_is_kept(streamer: Caller) -> None:
    context_management = {"applied_edits": cast("list[JSON]", [])}
    server = Server(timeout("T1"), with_earlier_delta(done(), context_management=context_management))
    message = await streamer(server)
    assert message.context_management is not None


@pytest.mark.parametrize("last_events", [1, 2], ids=["no-message-delta", "message-delta"])
async def test_resume_that_arrives_whole_in_message_start(streamer: Caller, last_events: int) -> None:
    reply = Reply("tool_use", A, container=CONTAINER)
    start: JSON = {"type": "message_start", "message": reply.message(2, "m")}
    server = Server(Reply("pause_turn", SEARCH, token="P"), [start, *reply.events(2, "m")[-last_events:]])
    message = await streamer(server)
    assert dump(message.content) == [SEARCH, A]
    assert (message.stop_reason, message.usage.output_tokens) == ("tool_use", 10)
    assert message.container is not None


@pytest.mark.parametrize("whole", [False, True], ids=["incremental", "whole"])
async def test_metadata_from_resumed_message_start_reaches_the_caller(streamer: Caller, whole: bool) -> None:
    reply = done(LONG)
    events = reply.events(2, "m")
    if whole:
        events[0]["message"] = reply.message(2, "m")
        events = [events[0], events[-1]]
    context = {
        "applied_edits": [{"type": "clear_tool_uses_20250919", "cleared_tool_uses": 2, "cleared_input_tokens": 30}]
    }
    changes = [{"type": "thinking_dropped", "reason": "model_binding_mismatch", "path": "messages.0.content.0"}]
    events[0]["message"].update(context_management=context, input_transformations=changes)

    message = await streamer(Server(timeout("T1"), events))

    assert message.context_management is not None and message.context_management.to_dict() == context
    assert message.input_transformations is not None and dump(message.input_transformations) == changes


async def test_final_delta_can_replace_the_resumed_starts_transformations(streamer: Caller) -> None:
    events = done(LONG).events(2, "m")
    events[0]["message"]["input_transformations"] = [
        {"type": "thinking_dropped", "reason": "model_binding_mismatch", "path": "messages.0.content.0"}
    ]
    events[-2]["input_transformations"] = []
    message = await streamer(Server(timeout("T1"), events))
    assert message.input_transformations == []


@pytest.mark.parametrize("block", [LONG, B], ids=["text", "tool-use"])
async def test_whole_resumed_block_replaces_an_incomplete_block(streamer: Caller, block: JSON) -> None:
    reply = done(block)
    whole: list[JSON] = [{"type": "message_start", "message": reply.message(2, "m")}, {"type": "message_stop"}]
    server = Server(timeout("T", A, block, cut=5), whole)
    message = await streamer(server)
    assert dump(message.content) == [A, block]
    assert server.resumes == [("T", assistant(A))]


async def test_last_middleware_added_applies(caller: Caller) -> None:
    server = Server(timeout("T1"), timeout("T2"))
    message = await caller(server, BetaAutoResumeMiddleware(max_resumes=3), BetaAutoResumeMiddleware(max_resumes=1))
    assert token_of(message) == "T2"


async def test_cannot_be_combined_with_the_fallback_middleware(caller: Caller) -> None:
    middleware = [BetaRefusalFallbackMiddleware([{"model": "other"}]), BetaAutoResumeMiddleware(max_resumes=3)]
    with pytest.raises(AnthropicError, match="does not support"):
        await caller(Server(), *middleware)
