from __future__ import annotations

import sys
import json
from typing import TYPE_CHECKING, Any, Dict, Iterator, AsyncIterator, cast
from datetime import timedelta
from typing_extensions import override

import httpx2

from ..._utils import lru_cache
from ..._streaming import ServerSentEvent

if TYPE_CHECKING:
    from botocore.model import Shape
    from botocore.eventstream import EventStreamMessage


def to_sse_response(response: httpx2.Response) -> httpx2.Response:
    headers = response.headers.copy()
    headers.pop("content-encoding", None)
    headers.pop("content-length", None)
    headers["content-type"] = "text/event-stream"
    return httpx2.Response(
        status_code=response.status_code,
        headers=headers,
        stream=SSEBody(response),
        request=response.request,
        extensions=response.extensions,
        history=response.history,
    )


class SSEBody(httpx2.SyncByteStream, httpx2.AsyncByteStream):
    def __init__(self, response: httpx2.Response) -> None:
        self._response = response

    @property
    def elapsed(self) -> timedelta:
        """`httpx2.Response.elapsed` reads this from `response.stream`."""
        return self._response.elapsed

    @override
    def __iter__(self) -> Iterator[bytes]:
        # Named so that it outlives the `finally`, as dropping it closes the response.
        events = AWSEventStreamDecoder().iter_bytes(self._response.iter_bytes())
        try:
            for sse in events:
                yield encode_sse(sse)
        finally:
            # As in `Stream`: closing a connection while Python exits can crash it.
            if sys.is_finalizing():
                self._response.is_closed = True

    @override
    async def __aiter__(self) -> AsyncIterator[bytes]:
        async for sse in AWSEventStreamDecoder().aiter_bytes(self._response.aiter_bytes()):
            yield encode_sse(sse)

    @override
    def close(self) -> None:
        self._response.close()

    @override
    async def aclose(self) -> None:
        await self._response.aclose()


def encode_sse(sse: ServerSentEvent) -> bytes:
    data = sse.data.replace("\n", "\ndata: ")
    return f"event: {sse.event}\ndata: {data}\n\n".encode()


@lru_cache(maxsize=None)
def get_response_stream_shape() -> Shape:
    from botocore.model import ServiceModel
    from botocore.loaders import Loader

    loader = Loader()
    bedrock_service_dict = loader.load_service_model("bedrock-runtime", "service-2")
    bedrock_service_model = ServiceModel(bedrock_service_dict)
    return bedrock_service_model.shape_for("ResponseStream")


class AWSEventStreamDecoder:
    def __init__(self) -> None:
        from botocore.parsers import EventStreamJSONParser

        self.parser = EventStreamJSONParser()

    def iter_bytes(self, iterator: Iterator[bytes]) -> Iterator[ServerSentEvent]:
        """Given an iterator that yields lines, iterate over it & yield every event encountered"""
        from botocore.eventstream import EventStreamBuffer

        event_stream_buffer = EventStreamBuffer()
        for chunk in iterator:
            event_stream_buffer.add_data(chunk)
            for event in event_stream_buffer:
                sse = self._parse_message_from_event(event)
                if sse:
                    yield sse

    async def aiter_bytes(self, iterator: AsyncIterator[bytes]) -> AsyncIterator[ServerSentEvent]:
        """Given an async iterator that yields lines, iterate over it & yield every event encountered"""
        from botocore.eventstream import EventStreamBuffer

        event_stream_buffer = EventStreamBuffer()
        async for chunk in iterator:
            event_stream_buffer.add_data(chunk)
            for event in event_stream_buffer:
                sse = self._parse_message_from_event(event)
                if sse:
                    yield sse

    def _parse_message_from_event(self, event: EventStreamMessage) -> ServerSentEvent | None:
        response_dict = event.to_response_dict()
        parsed_response = self.parser.parse(response_dict, get_response_stream_shape())
        if response_dict["status_code"] != 200:
            # an `exception`/`error` frame: surface it the way a first-party stream `error` event does
            error = parsed_response["Error"]
            data = {"type": "error", "error": {"type": error["Code"], "message": error["Message"]}}
            return ServerSentEvent(data=json.dumps(data), event="error")

        chunk = parsed_response.get("chunk")
        if not chunk:
            return None

        return _chunk_bytes_to_sse(chunk.get("bytes"))


def _chunk_bytes_to_sse(raw: bytes) -> ServerSentEvent | None:
    decoded = raw.decode()
    data: Any
    try:
        data = json.loads(decoded)
    except Exception:
        data = None

    if not isinstance(data, dict):
        return ServerSentEvent(data=decoded, event="completion")

    payload = cast("Dict[str, Any]", data)
    event_type = payload.get("type")
    if not isinstance(event_type, str):
        if "completion" not in payload:
            # neither a Messages event nor a legacy Text Completions chunk: there is no
            # event name to route it by, so skip it rather than mis-parse it downstream
            return None
        event_type = "completion"

    return ServerSentEvent(data=decoded, event=event_type)
