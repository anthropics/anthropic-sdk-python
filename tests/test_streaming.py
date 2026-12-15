from __future__ import annotations

from typing import Any, TypeVar, Iterator, AsyncIterator
from typing_extensions import override

import httpx2
import pytest
import httpcore2

from anthropic import (
    Anthropic,
    AnthropicError,
    AsyncAnthropic,
    APITimeoutError,
    APIConnectionError,
)
from anthropic._response import (
    APIResponse,
    AsyncAPIResponse,
    to_streamed_response_wrapper,
    async_to_streamed_response_wrapper,
)
from anthropic._streaming import Stream, AsyncStream, ServerSentEvent
from anthropic._exceptions import APIStatusError

from .utils import (
    STREAMS,
    ASYNC_STREAMS,
    Body,
    Held,
    AsyncHeld,
    FailingBody,
    collect,
    requester,
    async_collect,
    async_requester,
    without_collection,
)

_T = TypeVar("_T")


@pytest.mark.asyncio
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_basic(sync: bool, client: Anthropic, async_client: AsyncAnthropic) -> None:
    def body() -> Iterator[bytes]:
        yield b"event: completion\n"
        yield b'data: {"foo":true}\n'
        yield b"\n"

    iterator = make_event_iterator(content=body(), sync=sync, client=client, async_client=async_client)

    sse = await iter_next(iterator)
    assert sse.event == "completion"
    assert sse.json() == {"foo": True}

    await assert_empty_iter(iterator)


@pytest.mark.asyncio
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_data_missing_event(sync: bool, client: Anthropic, async_client: AsyncAnthropic) -> None:
    def body() -> Iterator[bytes]:
        yield b'data: {"foo":true}\n'
        yield b"\n"

    iterator = make_event_iterator(content=body(), sync=sync, client=client, async_client=async_client)

    sse = await iter_next(iterator)
    assert sse.event is None
    assert sse.json() == {"foo": True}

    await assert_empty_iter(iterator)


@pytest.mark.asyncio
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_event_missing_data(sync: bool, client: Anthropic, async_client: AsyncAnthropic) -> None:
    def body() -> Iterator[bytes]:
        yield b"event: ping\n"
        yield b"\n"

    iterator = make_event_iterator(content=body(), sync=sync, client=client, async_client=async_client)

    sse = await iter_next(iterator)
    assert sse.event == "ping"
    assert sse.data == ""

    await assert_empty_iter(iterator)


@pytest.mark.asyncio
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_multiple_events(sync: bool, client: Anthropic, async_client: AsyncAnthropic) -> None:
    def body() -> Iterator[bytes]:
        yield b"event: ping\n"
        yield b"\n"
        yield b"event: completion\n"
        yield b"\n"

    iterator = make_event_iterator(content=body(), sync=sync, client=client, async_client=async_client)

    sse = await iter_next(iterator)
    assert sse.event == "ping"
    assert sse.data == ""

    sse = await iter_next(iterator)
    assert sse.event == "completion"
    assert sse.data == ""

    await assert_empty_iter(iterator)


@pytest.mark.asyncio
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_multiple_events_with_data(sync: bool, client: Anthropic, async_client: AsyncAnthropic) -> None:
    def body() -> Iterator[bytes]:
        yield b"event: ping\n"
        yield b'data: {"foo":true}\n'
        yield b"\n"
        yield b"event: completion\n"
        yield b'data: {"bar":false}\n'
        yield b"\n"

    iterator = make_event_iterator(content=body(), sync=sync, client=client, async_client=async_client)

    sse = await iter_next(iterator)
    assert sse.event == "ping"
    assert sse.json() == {"foo": True}

    sse = await iter_next(iterator)
    assert sse.event == "completion"
    assert sse.json() == {"bar": False}

    await assert_empty_iter(iterator)


@pytest.mark.asyncio
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_multiple_data_lines_with_empty_line(sync: bool, client: Anthropic, async_client: AsyncAnthropic) -> None:
    def body() -> Iterator[bytes]:
        yield b"event: ping\n"
        yield b"data: {\n"
        yield b'data: "foo":\n'
        yield b"data: \n"
        yield b"data:\n"
        yield b"data: true}\n"
        yield b"\n\n"

    iterator = make_event_iterator(content=body(), sync=sync, client=client, async_client=async_client)

    sse = await iter_next(iterator)
    assert sse.event == "ping"
    assert sse.json() == {"foo": True}
    assert sse.data == '{\n"foo":\n\n\ntrue}'

    await assert_empty_iter(iterator)


@pytest.mark.asyncio
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_data_json_escaped_double_new_line(sync: bool, client: Anthropic, async_client: AsyncAnthropic) -> None:
    def body() -> Iterator[bytes]:
        yield b"event: ping\n"
        yield b'data: {"foo": "my long\\n\\ncontent"}'
        yield b"\n\n"

    iterator = make_event_iterator(content=body(), sync=sync, client=client, async_client=async_client)

    sse = await iter_next(iterator)
    assert sse.event == "ping"
    assert sse.json() == {"foo": "my long\n\ncontent"}

    await assert_empty_iter(iterator)


@pytest.mark.asyncio
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_multiple_data_lines(sync: bool, client: Anthropic, async_client: AsyncAnthropic) -> None:
    def body() -> Iterator[bytes]:
        yield b"event: ping\n"
        yield b"data: {\n"
        yield b'data: "foo":\n'
        yield b"data: true}\n"
        yield b"\n\n"

    iterator = make_event_iterator(content=body(), sync=sync, client=client, async_client=async_client)

    sse = await iter_next(iterator)
    assert sse.event == "ping"
    assert sse.json() == {"foo": True}

    await assert_empty_iter(iterator)


@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_special_new_line_character(
    sync: bool,
    client: Anthropic,
    async_client: AsyncAnthropic,
) -> None:
    def body() -> Iterator[bytes]:
        yield b'data: {"content":" culpa"}\n'
        yield b"\n"
        yield b'data: {"content":" \xe2\x80\xa8"}\n'
        yield b"\n"
        yield b'data: {"content":"foo"}\n'
        yield b"\n"

    iterator = make_event_iterator(content=body(), sync=sync, client=client, async_client=async_client)

    sse = await iter_next(iterator)
    assert sse.event is None
    assert sse.json() == {"content": " culpa"}

    sse = await iter_next(iterator)
    assert sse.event is None
    assert sse.json() == {"content": "  "}

    sse = await iter_next(iterator)
    assert sse.event is None
    assert sse.json() == {"content": "foo"}

    await assert_empty_iter(iterator)


READ_FAILURES: dict[str, tuple[type[Exception], type[APIConnectionError], str]] = {
    "dropped": (httpx2.RemoteProtocolError, APIConnectionError, "Connection to example.com failed: failed"),
    "timed out": (httpx2.ReadTimeout, APITimeoutError, "Request to example.com timed out after 5s"),
    "not an httpx2 error": (httpcore2.ConnectionNotAvailable, APIConnectionError, "Connection error."),
}


RAW_READS = ["read", "iter_lines", "http_response"]


def read_raw(response: APIResponse[Any], read: str) -> None:
    if read == "read":
        response.read()
    elif read == "iter_lines":
        list(response.iter_lines())
    else:
        response.http_response.read()


async def async_read_raw(response: AsyncAPIResponse[Any], read: str) -> None:
    if read == "read":
        await response.read()
    elif read == "iter_lines":
        async for _ in response.iter_lines():
            pass
    else:
        await response.http_response.aread()


# The test suite turns warnings, and exceptions that nothing can catch, into failures, so every test checks for silence.


class TestSync:
    @pytest.mark.parametrize("held", STREAMS.values(), ids=STREAMS)
    def test_dropped_response_is_closed_at_once(self, client: Anthropic, held: Held[Any, Any]) -> None:
        body = Body()

        with without_collection():
            items = held.iterate(held.keep(held.request(requester(client, body))))
            next(items)
            del items
            assert body.closes == 1

        collect(client)
        assert body.closes == 1

    @pytest.mark.parametrize("held", STREAMS.values(), ids=STREAMS)
    def test_held_response_stays_open(self, client: Anthropic, held: Held[Any, Any]) -> None:
        body = Body()
        kept = held.keep(held.request(requester(client, body)))
        collect(client)
        assert body.closes == 0

        items = held.iterate(kept)
        del kept
        next(items)
        collect(client)
        assert body.closes == 0

        next(items)
        del items
        collect(client)
        assert body.closes == 1

    def test_stream_has_what_its_subclass_sets_after_init(self, client: Anthropic) -> None:
        class Tagged(Stream[object]):
            def __init__(self, **kwargs: Any) -> None:
                super().__init__(**kwargs)
                self.tag = "tag"

            @override
            def __stream__(self) -> Iterator[object]:
                for _ in super().__stream__():
                    yield self.tag

        assert next(requester(client, Body(), stream_cls=Tagged)()) == "tag"

    @pytest.mark.parametrize("error, raised, message", READ_FAILURES.values(), ids=READ_FAILURES)
    def test_failed_read_raises_connection_error(
        self,
        client: Anthropic,
        error: type[Exception],
        raised: type[APIConnectionError],
        message: str,
    ) -> None:
        body = FailingBody(error("failed"))
        stream = requester(client.with_options(base_url="https://example.com", timeout=5), body)()
        next(stream)

        with pytest.raises(raised) as exc_info:
            next(stream)

        assert type(exc_info.value) is raised
        assert str(exc_info.value) == message
        assert exc_info.value.__cause__ is body.error

    @pytest.mark.parametrize("read", RAW_READS)
    def test_failed_read_of_raw_response_raises_connection_error(self, client: Anthropic, read: str) -> None:
        body = FailingBody(httpx2.RemoteProtocolError("dropped"))

        with to_streamed_response_wrapper(requester(client, body))() as response:
            with pytest.raises(APIConnectionError) as exc_info:
                read_raw(response, read)

        assert exc_info.value.__cause__ is body.error

    @pytest.mark.parametrize("stream", [True, False], ids=["streamed", "not streamed"])
    def test_cut_off_error_body_raises_status_error(self, client: Anthropic, stream: bool) -> None:
        requests: list[httpx2.Request] = []

        def respond(request: httpx2.Request) -> httpx2.Response:
            requests.append(request)
            return httpx2.Response(400, stream=FailingBody(httpx2.RemoteProtocolError("dropped")))

        client = client.with_options(http_client=httpx2.Client(transport=httpx2.MockTransport(respond)))

        with pytest.raises(APIStatusError) as exc_info:
            client.get("/stream", cast_to=object, stream=stream, stream_cls=Stream[object])

        assert exc_info.value.status_code == 400
        assert len(requests) == 1

    def test_response_without_stream(self, client: Anthropic, monkeypatch: pytest.MonkeyPatch) -> None:
        response = httpx2.Response(200, request=httpx2.Request("GET", "https://example.com"))
        del response.stream

        def send(*_: object, **__: object) -> httpx2.Response:
            return response

        monkeypatch.setattr(httpx2.Client, "send", send)

        stream = client.get("/stream", cast_to=object, stream=True, stream_cls=Stream[object])

        assert stream.response is response

    @pytest.mark.parametrize("error", [AnthropicError, RuntimeError])
    def test_other_error_from_read_is_not_wrapped(self, client: Anthropic, error: type[Exception]) -> None:
        body = FailingBody(error("failed"))
        stream = requester(client, body)()
        next(stream)

        with pytest.raises(error) as exc_info:
            next(stream)

        assert exc_info.value is body.error


class TestAsync:
    @pytest.mark.parametrize("held", ASYNC_STREAMS.values(), ids=ASYNC_STREAMS)
    async def test_dropped_response_is_closed_at_once(
        self, async_client: AsyncAnthropic, held: AsyncHeld[Any, Any]
    ) -> None:
        body = Body()

        with without_collection():
            items = held.iterate(held.keep(await held.request(async_requester(async_client, body))))
            await anext(items)
            del items
            await body.wait_closed()

        await async_collect(async_client)
        assert body.closes == 1

    @pytest.mark.parametrize("held", ASYNC_STREAMS.values(), ids=ASYNC_STREAMS)
    async def test_held_response_stays_open(self, async_client: AsyncAnthropic, held: AsyncHeld[Any, Any]) -> None:
        body = Body()
        kept = held.keep(await held.request(async_requester(async_client, body)))
        await async_collect(async_client)
        assert body.closes == 0

        items = held.iterate(kept)
        del kept
        await anext(items)
        await async_collect(async_client)
        assert body.closes == 0

        await anext(items)
        del items
        await body.wait_closed()

    async def test_stream_has_what_its_subclass_sets_after_init(self, async_client: AsyncAnthropic) -> None:
        class Tagged(AsyncStream[object]):
            def __init__(self, **kwargs: Any) -> None:
                super().__init__(**kwargs)
                self.tag = "tag"

            @override
            async def __stream__(self) -> AsyncIterator[object]:
                async for _ in super().__stream__():
                    yield self.tag

        assert await anext(await async_requester(async_client, Body(), stream_cls=Tagged)()) == "tag"

    @pytest.mark.parametrize("error, raised, message", READ_FAILURES.values(), ids=READ_FAILURES)
    async def test_failed_read_raises_connection_error(
        self,
        async_client: AsyncAnthropic,
        error: type[Exception],
        raised: type[APIConnectionError],
        message: str,
    ) -> None:
        body = FailingBody(error("failed"))
        stream = await async_requester(async_client.with_options(base_url="https://example.com", timeout=5), body)()
        await anext(stream)

        with pytest.raises(raised) as exc_info:
            await anext(stream)

        assert type(exc_info.value) is raised
        assert str(exc_info.value) == message
        assert exc_info.value.__cause__ is body.error

    @pytest.mark.parametrize("read", RAW_READS)
    async def test_failed_read_of_raw_response_raises_connection_error(
        self, async_client: AsyncAnthropic, read: str
    ) -> None:
        body = FailingBody(httpx2.RemoteProtocolError("dropped"))

        async with async_to_streamed_response_wrapper(async_requester(async_client, body))() as response:
            with pytest.raises(APIConnectionError) as exc_info:
                await async_read_raw(response, read)

        assert exc_info.value.__cause__ is body.error

    @pytest.mark.parametrize("stream", [True, False], ids=["streamed", "not streamed"])
    async def test_cut_off_error_body_raises_status_error(self, async_client: AsyncAnthropic, stream: bool) -> None:
        requests: list[httpx2.Request] = []

        def respond(request: httpx2.Request) -> httpx2.Response:
            requests.append(request)
            return httpx2.Response(400, stream=FailingBody(httpx2.RemoteProtocolError("dropped")))

        async_client = async_client.with_options(
            http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(respond))
        )

        with pytest.raises(APIStatusError) as exc_info:
            await async_client.get("/stream", cast_to=object, stream=stream, stream_cls=AsyncStream[object])

        assert exc_info.value.status_code == 400
        assert len(requests) == 1

    async def test_response_without_stream(self, async_client: AsyncAnthropic, monkeypatch: pytest.MonkeyPatch) -> None:
        response = httpx2.Response(200, request=httpx2.Request("GET", "https://example.com"))
        del response.stream

        async def send(*_: object, **__: object) -> httpx2.Response:
            return response

        monkeypatch.setattr(httpx2.AsyncClient, "send", send)

        stream = await async_client.get("/stream", cast_to=object, stream=True, stream_cls=AsyncStream[object])

        assert stream.response is response

    @pytest.mark.parametrize("error", [AnthropicError, RuntimeError])
    async def test_other_error_from_read_is_not_wrapped(
        self, async_client: AsyncAnthropic, error: type[Exception]
    ) -> None:
        body = FailingBody(error("failed"))
        stream = await async_requester(async_client, body)()
        await anext(stream)

        with pytest.raises(error) as exc_info:
            await anext(stream)

        assert exc_info.value is body.error


@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_multi_byte_character_multiple_chunks(
    sync: bool,
    client: Anthropic,
    async_client: AsyncAnthropic,
) -> None:
    def body() -> Iterator[bytes]:
        yield b'data: {"content":"'
        # bytes taken from the string 'известни' and arbitrarily split
        # so that some multi-byte characters span multiple chunks
        yield b"\xd0"
        yield b"\xb8\xd0\xb7\xd0"
        yield b"\xb2\xd0\xb5\xd1\x81\xd1\x82\xd0\xbd\xd0\xb8"
        yield b'"}\n'
        yield b"\n"

    iterator = make_event_iterator(content=body(), sync=sync, client=client, async_client=async_client)

    sse = await iter_next(iterator)
    assert sse.event is None
    assert sse.json() == {"content": "известни"}


@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_error_type(
    sync: bool,
    client: Anthropic,
    async_client: AsyncAnthropic,
) -> None:
    def body() -> Iterator[bytes]:
        yield b"event: error\n"
        yield b'data: {"type": "error", "error": {"type": "overloaded_error", "message": "Overloaded"}}\n\n'

    iterator = make_stream_iterator(content=body(), sync=sync, client=client, async_client=async_client)

    with pytest.raises(APIStatusError) as exc_info:
        await iter_next(iterator)

    assert exc_info.value.type == "overloaded_error"
    assert "Overloaded" in str(exc_info.value)


def test_isinstance_check(client: Anthropic, async_client: AsyncAnthropic) -> None:
    async_stream = AsyncStream(cast_to=object, client=async_client, response=httpx2.Response(200, content=b"foo"))
    assert isinstance(async_stream, AsyncStream)

    sync_stream = Stream(cast_to=object, client=client, response=httpx2.Response(200, content=b"foo"))
    assert isinstance(sync_stream, Stream)


async def to_aiter(iter: Iterator[bytes]) -> AsyncIterator[bytes]:
    for chunk in iter:
        yield chunk


async def iter_next(iter: Iterator[_T] | AsyncIterator[_T]) -> _T:
    if isinstance(iter, AsyncIterator):
        return await iter.__anext__()

    return next(iter)


async def assert_empty_iter(iter: Iterator[ServerSentEvent] | AsyncIterator[ServerSentEvent]) -> None:
    with pytest.raises((StopAsyncIteration, RuntimeError)):
        await iter_next(iter)


def make_event_iterator(
    content: Iterator[bytes],
    *,
    sync: bool,
    client: Anthropic,
    async_client: AsyncAnthropic,
) -> Iterator[ServerSentEvent] | AsyncIterator[ServerSentEvent]:
    if sync:
        return Stream(cast_to=object, client=client, response=httpx2.Response(200, content=content))._iter_events()

    return AsyncStream(
        cast_to=object, client=async_client, response=httpx2.Response(200, content=to_aiter(content))
    )._iter_events()


# Unlike make_event_iterator which only parses SSE events using _iter_events(),
# this helper uses __stream__() to process the full stream pipeline including
# parsing message objects and converting error events into raised exceptions.
def make_stream_iterator(
    content: Iterator[bytes],
    *,
    sync: bool,
    client: Anthropic,
    async_client: AsyncAnthropic,
) -> AsyncIterator[object] | Iterator[object]:
    if sync:
        return Stream(
            cast_to=object,
            client=client,
            response=httpx2.Response(200, content=content, request=httpx2.Request("GET", "https://example.com")),
        ).__stream__()

    return AsyncStream(
        cast_to=object,
        client=async_client,
        response=httpx2.Response(200, content=to_aiter(content), request=httpx2.Request("GET", "https://example.com")),
    ).__stream__()


@pytest.mark.asyncio
@pytest.mark.parametrize("context_manager", [False, True])
async def test_cancelled_async_stream_finishes_response_cleanup(
    async_client: AsyncAnthropic, context_manager: bool
) -> None:
    import asyncio

    import anyio

    waiting = anyio.Event()
    closed: list[bool] = []
    cancellations: list[bool] = []

    class Body(httpx2.AsyncByteStream):
        async def __aiter__(self) -> AsyncIterator[bytes]:
            yield b'event: message_start\ndata: {"type":"message_start","message":{"id":"synthetic","type":"message","role":"assistant","content":[],"model":"synthetic","stop_reason":null,"stop_sequence":null,"usage":{"input_tokens":1,"output_tokens":0}}}\n\n'
            waiting.set()
            await anyio.sleep_forever()

        async def aclose(self) -> None:
            await anyio.lowlevel.checkpoint()
            closed.append(True)

    stream = AsyncStream(
        cast_to=object,
        client=async_client,
        response=httpx2.Response(
            200,
            headers={"content-type": "text/event-stream"},
            stream=Body(),
            request=httpx2.Request("POST", "https://example.com"),
        ),
    )

    async def read() -> None:
        try:
            if context_manager:
                async with stream:
                    async for _ in stream:
                        pass
            else:
                async for _ in stream:
                    pass
        except asyncio.CancelledError:
            cancellations.append(True)
            raise

    with anyio.fail_after(5):
        async with anyio.create_task_group() as tasks:
            tasks.start_soon(read)
            await waiting.wait()
            tasks.cancel_scope.cancel()

    assert cancellations == [True]
    assert closed == [True]
