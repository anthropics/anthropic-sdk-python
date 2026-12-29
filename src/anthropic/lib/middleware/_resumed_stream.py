from __future__ import annotations

from typing import Any
from contextlib import suppress
from collections.abc import Callable, Iterator, Awaitable, AsyncIterator
from typing_extensions import override

import httpx2

from ._wire import emit, backfill, safe_json, json_dumps, passthrough_sse
from ..._utils import consume_sync_iterator, consume_async_iterator
from ..._compat import get_model_fields
from ..._models import construct_type_unchecked
from ..._response import APIResponse, AsyncAPIResponse
from ..._streaming import Stream, AsyncStream, ServerSentEvent
from ...types.beta import BetaMessage, BetaRawMessageDeltaEvent, BetaRawMessageStreamEvent
from .._resumption import to_incomplete_content
from ..._exceptions import APIConnectionError
from ._resumed_turn import ResumedTurn
from ...types.beta.beta_raw_message_delta_event import Delta


class JoinedStream(httpx2.SyncByteStream):
    """Joins the streams of a turn into one. `read` reads the current response, and `resume` sends the next request."""

    def __init__(
        self,
        turn: ResumedTurn[APIResponse[Any]],
        *,
        read: Callable[[StreamPart], Iterator[ServerSentEvent]],
        resume: Callable[[], None],
    ) -> None:
        self._turn = turn
        self._read = read
        self._resume = resume

    @override
    def __iter__(self) -> Iterator[bytes]:
        part = StreamPart(self._turn, held=None)
        while True:
            events = self._read(part)
            for sse in events:
                yield from part.feed(sse)
                if sse.event == "message_stop":
                    break
            if self._turn.closed:
                return
            if not part.start_resume():
                break
            with suppress(APIConnectionError):
                consume_sync_iterator(events)
            part = StreamPart(self._turn, held=part.held)
            if not self._turn.closed:
                self._resume()
            if self._turn.closed:
                self.close()
                return

        yield from part.ending()
        yield from map(passthrough_sse, events)

    @override
    def close(self) -> None:
        self._turn.closed = True
        self._turn.response.close()


class AsyncJoinedStream(httpx2.AsyncByteStream):
    def __init__(
        self,
        turn: ResumedTurn[AsyncAPIResponse[Any]],
        *,
        read: Callable[[StreamPart], AsyncIterator[ServerSentEvent]],
        resume: Callable[[], Awaitable[None]],
    ) -> None:
        self._turn = turn
        self._read = read
        self._resume = resume

    @override
    async def __aiter__(self) -> AsyncIterator[bytes]:
        part = StreamPart(self._turn, held=None)
        while True:
            events = self._read(part)
            async for sse in events:
                for frame in part.feed(sse):
                    yield frame
                if sse.event == "message_stop":
                    break
            if self._turn.closed:
                return
            if not await part.async_start_resume():
                break
            with suppress(APIConnectionError):
                await consume_async_iterator(events)
            part = StreamPart(self._turn, held=part.held)
            if not self._turn.closed:
                await self._resume()
            if self._turn.closed:
                await self.aclose()
                return

        for frame in part.ending():
            yield frame
        async for sse in events:
            yield passthrough_sse(sse)

    @override
    async def aclose(self) -> None:
        self._turn.closed = True
        await self._turn.response.close()


class SSEStream(Stream[BetaRawMessageStreamEvent]):
    """Reads a joined stream, which is always Server-Sent Events, even if the client's API streams another format."""

    @override
    def _iter_events(self) -> Iterator[ServerSentEvent]:
        return self.raw_events(self.response)


class AsyncSSEStream(AsyncStream[BetaRawMessageStreamEvent]):
    @override
    async def _iter_events(self) -> AsyncIterator[ServerSentEvent]:
        async for sse in self.raw_events(self.response):
            yield sse


class StreamPart:
    """One response of a joined stream. It holds back the `content_block_stop` event of an incomplete block, because
    the next response may continue the block."""

    def __init__(self, turn: ResumedTurn[Any], *, held: bytes | None) -> None:
        self.held = held
        self._repeats_held_block = held is not None
        self._turn = turn
        self._index_offset = len(turn.content)
        self._message = MessageBuilder()
        self._tail: list[ServerSentEvent] = []
        self._joined: dict[str, Any] = {}

    def feed(self, sse: ServerSentEvent) -> list[bytes]:
        """The frames to forward for `sse`."""
        if sse.event in ("message_delta", "message_stop"):
            if sse.event == "message_delta":
                self._message.apply_message_delta(sse.json())
            self._tail.append(sse)
            return []
        if sse.event == "message_start":
            self._message.start = sse.json()["message"]
            return self._feed_whole_message(self._message.start) if self._turn.resumed else [passthrough_sse(sse)]
        if sse.event in ("content_block_start", "content_block_delta", "content_block_stop"):
            return self._feed_block_event(sse)
        if sse.event == "error" and (request_id := self._turn.response.request_id):
            self._turn.joined_headers["request-id"] = request_id
        return [passthrough_sse(sse)]

    def _feed_whole_message(self, message: dict[str, Any]) -> list[bytes]:
        if message.get("stop_reason") is None:
            return []

        if message["content"]:
            # A whole block replaces the held partial block; there are no deltas to extend it.
            self._repeats_held_block = False

        events: list[dict[str, Any]] = []
        for index, block in enumerate(message["content"]):
            events.append({"type": "content_block_start", "index": index, "content_block": block})
            events.append({"type": "content_block_stop", "index": index, "incomplete": False})
        delta = {key: message.get(key) for key in get_model_fields(Delta)}
        events.append({"type": "message_delta", "delta": delta, "usage": message["usage"]})
        return [
            frame
            for event in events
            for frame in self.feed(ServerSentEvent(event=event["type"], data=json_dumps(event)))
        ]

    def _feed_block_event(self, sse: ServerSentEvent) -> list[bytes]:
        event = sse.json()
        self._message.feed(event)

        released: list[bytes] = []
        if self.held is not None and sse.event == "content_block_start":
            repeats, self._repeats_held_block = self._repeats_held_block, False
            if repeats and event["content_block"]["type"] != "fallback":
                return []
            released = self.release()
        elif self.held is not None and event.get("replayed"):
            return []

        frame = emit(event["type"], {**event, "index": event["index"] + self._index_offset})
        if sse.event == "content_block_stop":
            self.held = None
            if event.get("incomplete"):
                self.held = frame
                return []
        return [*released, frame]

    def release(self) -> list[bytes]:
        held, self.held = self.held, None
        return [] if held is None else [held]

    @property
    def _is_complete(self) -> bool:
        return [sse.event for sse in self._tail[-2:]] == ["message_delta", "message_stop"]

    def start_resume(self) -> bool:
        """Add the response to the turn, and return whether to resume the turn."""
        if not self._is_complete:
            return False
        self._joined = self._turn.join(self._message.build())
        return self._turn.start_resume(self._joined)

    async def async_start_resume(self) -> bool:
        if not self._is_complete:
            return False
        self._joined = self._turn.join(self._message.build())
        return await self._turn.async_start_resume(self._joined)

    def snapshot(self) -> BetaMessage | None:
        if not self._message.start:
            return None
        return construct_type_unchecked(type_=BetaMessage, value=self._message.build())

    def ending(self) -> list[bytes]:
        if not self._turn.resumed or not self._is_complete:
            return [*self.release(), *map(passthrough_sse, self._tail)]

        event = self._tail[-2].json()
        event["delta"]["container"] = self._joined["container"]
        event["usage"] = self._joined["usage"]
        # A resumed response's message_start is hidden from the caller.
        for key in get_model_fields(BetaRawMessageDeltaEvent):
            if event.get(key) is None and self._joined.get(key) is not None:
                event[key] = self._joined[key]
        earlier = map(passthrough_sse, self._tail[:-2])
        return [*self.release(), *earlier, emit("message_delta", event), passthrough_sse(self._tail[-1])]


class MessageBuilder:
    """Builds a message from its stream events. It keeps plain JSON, so that the API gets its blocks back unchanged."""

    def __init__(self) -> None:
        self.start: dict[str, Any] = {}
        self._content: list[dict[str, Any]] = []
        self._incomplete: list[dict[str, Any]] = []
        self._block: dict[str, Any] = {}
        self._partial_json = ""

    def feed(self, event: dict[str, Any]) -> None:
        if event["type"] == "content_block_start":
            self._block = dict(event["content_block"])
            self._partial_json = ""
            self._incomplete = []
            if self._block["type"] == "fallback":
                self.start["model"] = self._block["to"]["model"]
        elif event["type"] == "content_block_delta":
            self._apply_delta(event["delta"])
        elif event.get("incomplete"):
            self._incomplete = to_incomplete_content(self._block, self._partial_json)
        else:
            if self._partial_json:
                self._block["input"] = safe_json(self._partial_json)
            self._content.append(self._block)

    def _apply_delta(self, delta: dict[str, Any]) -> None:
        field = delta["type"].removesuffix("_delta")
        if field == "input_json":
            self._partial_json += delta["partial_json"]
        elif field == "citations":
            self._block["citations"] = [*(self._block.get("citations") or []), delta["citation"]]
        elif field in ("signature", "compaction"):
            self._block.update({key: value for key, value in delta.items() if key != "type"})
        elif field == self._block["type"] and field in delta:
            self._block[field] += delta[field]

    def apply_message_delta(self, event: dict[str, Any]) -> None:
        fields = {**event, **event["delta"], "usage": backfill(event["usage"], self.start["usage"])}
        self.start.update(
            {key: value for key, value in fields.items() if key not in ("type", "delta") and value is not None}
        )

    def build(self) -> dict[str, Any]:
        return {**self.start, "content": self._content or self.start["content"], "incomplete_content": self._incomplete}
