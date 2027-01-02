from __future__ import annotations

from typing import TYPE_CHECKING, Any
from functools import partial
from collections.abc import Iterator, AsyncIterator

from ._params import TurnOverrides
from ..._compat import model_dump
from .._tracing import share_message_snapshot
from ..._request import APIRequest
from ..._response import APIResponse, AsyncAPIResponse
from ..._streaming import Stream, AsyncStream, ServerSentEvent
from ...types.beta import BetaMessage, BetaRawMessageStreamEvent
from ._thread_state import ThreadState
from ..middleware._wire import json_dumps
from ..middleware._auto_resume import BetaAutoResumeMiddleware
from ..middleware._resumed_turn import ResumedTurn, _ResponseT
from ..middleware._resumed_stream import SSEStream, StreamPart, JoinedStream, AsyncSSEStream, AsyncJoinedStream

if TYPE_CHECKING:
    from ._beta_threads import BetaMessageThread, BetaAsyncMessageThread


class BaseAutoResume:
    """One turn of a thread, resumed within the limits of `middleware`."""

    def __init__(self, state: ThreadState[Any, Any], *, middleware: BetaAutoResumeMiddleware) -> None:
        self._state = state
        self._middleware = middleware

    def _start_turn(self, first: _ResponseT) -> ResumedTurn[_ResponseT]:
        request = APIRequest(options=first._options, cast_to=BetaMessage, stream=first._is_sse_stream)
        return self._middleware._start_turn(request, first)

    def _to_sse(self, event: BetaRawMessageStreamEvent) -> ServerSentEvent:
        if event.type == "message_start":
            self._state.stream_started(event.message.id)
        data = model_dump(event, exclude_unset=True, mode="json", by_alias=True, warnings=False)
        return ServerSentEvent(event=event.type, data=json_dumps(data))


class AutoResume(BaseAutoResume):
    _response: APIResponse[Any]

    def __init__(self, thread: BetaMessageThread[Any], *, middleware: BetaAutoResumeMiddleware) -> None:
        super().__init__(thread._state, middleware=middleware)
        self._thread = thread

    def send(self, overrides: TurnOverrides) -> BetaMessage:
        first = self._create(overrides, stream=False)
        turn = self._start_turn(first)
        while turn.start_resume(joined := turn.join(turn.response.json())):
            self._resume(turn, stream=False)
        return turn.respond_with_message(joined).parse()

    def stream(self, overrides: TurnOverrides) -> Stream[BetaRawMessageStreamEvent]:
        first = self._create(overrides, stream=True)
        turn = self._start_turn(first)
        body = JoinedStream(turn, read=self._read_events, resume=partial(self._resume, turn, stream=True))
        return turn.respond(body, SSEStream).parse()

    def _read_events(self, part: StreamPart) -> Iterator[ServerSentEvent]:
        stream = self._response.parse()
        share_message_snapshot(stream, part.snapshot)
        for event in stream:
            yield self._to_sse(event)

    def _resume(self, turn: ResumedTurn[APIResponse[Any]], *, stream: bool) -> None:
        self._state.record_stop(turn.last_stop)
        turn.response = self._create({"resumption": {"type": "enabled"}}, stream=stream)

    def _create(self, overrides: TurnOverrides, *, stream: bool) -> APIResponse[Any]:
        create = self._thread._client.beta.messages.with_raw_response.create
        self._response = self._thread._create_with_recovery(
            lambda arguments: create(**arguments, stream=stream),
            overrides,
            stream=stream,
        )
        return self._response


class AsyncAutoResume(BaseAutoResume):
    _response: AsyncAPIResponse[Any]

    def __init__(self, thread: BetaAsyncMessageThread[Any], *, middleware: BetaAutoResumeMiddleware) -> None:
        super().__init__(thread._state, middleware=middleware)
        self._thread = thread

    async def send(self, overrides: TurnOverrides) -> BetaMessage:
        first = await self._create(overrides, stream=False)
        turn = self._start_turn(first)
        while await turn.async_start_resume(joined := turn.join(await turn.response.json())):
            await self._resume(turn, stream=False)
        return await turn.respond_with_message(joined).parse()

    async def stream(self, overrides: TurnOverrides) -> AsyncStream[BetaRawMessageStreamEvent]:
        first = await self._create(overrides, stream=True)
        turn = self._start_turn(first)
        body = AsyncJoinedStream(turn, read=self._read_events, resume=partial(self._resume, turn, stream=True))
        return await turn.respond(body, AsyncSSEStream).parse()

    async def _read_events(self, part: StreamPart) -> AsyncIterator[ServerSentEvent]:
        stream = await self._response.parse()
        share_message_snapshot(stream, part.snapshot)
        async for event in stream:
            yield self._to_sse(event)

    async def _resume(self, turn: ResumedTurn[AsyncAPIResponse[Any]], *, stream: bool) -> None:
        self._state.record_stop(turn.last_stop)
        turn.response = await self._create({"resumption": {"type": "enabled"}}, stream=stream)

    async def _create(self, overrides: TurnOverrides, *, stream: bool) -> AsyncAPIResponse[Any]:
        create = self._thread._client.beta.messages.with_raw_response.create
        self._response = await self._thread._create_with_recovery(
            lambda arguments: create(**arguments, stream=stream),
            overrides,
            stream=stream,
        )
        return self._response


class Turn:
    """One turn of a thread, sent as one request."""

    def __init__(self, thread: BetaMessageThread[Any]) -> None:
        self._create = thread._create_with_recovery
        self._messages = thread._client.beta.messages

    def send(self, overrides: TurnOverrides) -> BetaMessage:
        return self._create(lambda arguments: self._messages.create(**arguments), overrides, stream=False)

    def stream(self, overrides: TurnOverrides) -> Stream[BetaRawMessageStreamEvent]:
        return self._create(lambda arguments: self._messages.create(**arguments, stream=True), overrides, stream=True)


class AsyncTurn:
    def __init__(self, thread: BetaAsyncMessageThread[Any]) -> None:
        self._create = thread._create_with_recovery
        self._messages = thread._client.beta.messages

    async def send(self, overrides: TurnOverrides) -> BetaMessage:
        return await self._create(lambda arguments: self._messages.create(**arguments), overrides, stream=False)

    async def stream(self, overrides: TurnOverrides) -> AsyncStream[BetaRawMessageStreamEvent]:
        return await self._create(
            lambda arguments: self._messages.create(**arguments, stream=True), overrides, stream=True
        )
