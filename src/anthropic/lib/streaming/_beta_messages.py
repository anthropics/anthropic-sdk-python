from __future__ import annotations

import json
import builtins
from types import TracebackType
from typing import TYPE_CHECKING, Any, Type, Generic, Callable, cast
from typing_extensions import Self, Iterator, Awaitable, AsyncIterator, assert_never

import httpx2
from pydantic import BaseModel

from anthropic.types.beta.beta_tool_use_block import BetaToolUseBlock
from anthropic.types.beta.beta_mcp_tool_use_block import BetaMCPToolUseBlock
from anthropic.types.beta.beta_server_tool_use_block import BetaServerToolUseBlock

from ..._types import NotGiven, not_given
from ..._utils import is_dict, is_list, consume_sync_iterator, consume_async_iterator
from ..._compat import cached_property
from ..._models import construct_type, construct_type_unchecked
from .._tracing import share_message_snapshot, withhold_message_snapshot
from ._messages import build
from ._beta_types import (
    BetaCitationEvent,
    BetaThinkingEvent,
    BetaInputJsonEvent,
    BetaSignatureEvent,
    BetaCompactionEvent,
    ParsedBetaTextEvent,
    ParsedBetaMessageStopEvent,
    ParsedBetaMessageStreamEvent,
    ParsedBetaContentBlockStopEvent,
)
from ..._streaming import Stream, AsyncStream
from ...types.beta import BetaRawMessageStreamEvent, BetaIncompleteContentBlock
from .._resumption import to_incomplete_content
from ..._utils._utils import is_given
from .._parse._response import ResponseFormatT, parse_text
from ...types.beta.beta_usage import BetaUsage
from ...types.beta.parsed_beta_message import ParsedBetaMessage, ParsedBetaContentBlock
from ...types.beta.beta_message_delta_usage import BetaMessageDeltaUsage


class BetaMessageStream(Generic[ResponseFormatT]):
    @cached_property
    def text_stream(self) -> Iterator[str]:
        """Iterator over just the text deltas in the stream.

        ```py
        for text in stream.text_stream:
            print(text, end="", flush=True)
        print()
        ```
        """
        # made on first use, as a generator that is never started would keep the stream in a reference cycle
        return self.__stream_text__()

    def __init__(
        self,
        raw_stream: Stream[BetaRawMessageStreamEvent],
        output_format: ResponseFormatT | NotGiven,
    ) -> None:
        self._raw_stream = raw_stream
        self._iterator = self.__stream__()
        self._message_complete = False
        self._completed_blocks = 0
        self.__final_message_snapshot: ParsedBetaMessage[ResponseFormatT] | None = None
        self.__json_bufs: dict[int, bytes] = {}
        self.__output_format = output_format
        share_message_snapshot(raw_stream, self._current_snapshot_or_none)

    @property
    def response(self) -> httpx2.Response:
        return self._raw_stream.response

    @property
    def request_id(self) -> str | None:
        return self.response.headers.get("request-id")  # type: ignore[no-any-return]

    @property
    def workspace_id(self) -> str | None:
        return self.response.headers.get("anthropic-workspace-id")  # type: ignore[no-any-return]

    def __next__(self) -> ParsedBetaMessageStreamEvent[ResponseFormatT]:
        return self._iterator.__next__()

    def __iter__(self) -> Iterator[ParsedBetaMessageStreamEvent[ResponseFormatT]]:
        for item in self._iterator:
            yield item

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        """
        Close the response and release the connection.

        Automatically called if the response body is read to completion.
        """
        self._raw_stream.close()

    def get_final_message(self) -> ParsedBetaMessage[ResponseFormatT]:
        """Waits until the stream has been read to completion and returns
        the accumulated `Message` object.
        """
        self.until_done()
        assert self.__final_message_snapshot is not None
        return self.__final_message_snapshot

    def get_final_text(self) -> str:
        """Returns all `text` content blocks concatenated together.

        > [!NOTE]
        > Currently the API will only respond with a single content block.

        Will raise an error if no `text` content blocks were returned.
        """
        message = self.get_final_message()
        text_blocks: list[str] = []
        for block in message.content:
            if block.type == "text":
                text_blocks.append(block.text)

        if not text_blocks:
            raise RuntimeError(
                f".get_final_text() can only be called when the API returns a `text` content block.\nThe API returned {','.join([b.type for b in message.content])} content block type(s) that you can access by calling get_final_message().content"
            )

        return "".join(text_blocks)

    def until_done(self) -> None:
        """Blocks until the stream has been consumed"""
        consume_sync_iterator(self)

    @property
    def current_message_snapshot(self) -> ParsedBetaMessage[ResponseFormatT]:
        assert self.__final_message_snapshot is not None
        return self.__final_message_snapshot

    def _current_snapshot_or_none(self) -> ParsedBetaMessage[ResponseFormatT] | None:
        return self.__final_message_snapshot

    def __stream__(self) -> Iterator[ParsedBetaMessageStreamEvent[ResponseFormatT]]:
        request_headers: httpx2.Headers | None = None
        for sse_event in self._raw_stream:
            if self.__final_message_snapshot is None and sse_event.type != "message_start":
                yield cast("ParsedBetaMessageStreamEvent[ResponseFormatT]", sse_event)
                continue

            try:
                if request_headers is None:
                    request_headers = beta_request_headers(self.response.request)
                self.__final_message_snapshot = accumulate_event(
                    event=sse_event,
                    current_snapshot=self.__final_message_snapshot,
                    json_bufs=self.__json_bufs,
                    request_headers=request_headers,
                    output_format=self.__output_format,
                )
            except Exception:
                withhold_message_snapshot(self._raw_stream)
                raise
            if sse_event.type == "content_block_stop":
                self._completed_blocks = len(self.current_message_snapshot.content)
            elif sse_event.type == "message_stop":
                self._message_complete = True

            events_to_fire = build_events(event=sse_event, message_snapshot=self.current_message_snapshot)
            for event in events_to_fire:
                yield event

    def __stream_text__(self) -> Iterator[str]:
        for chunk in self:
            if chunk.type == "content_block_delta" and chunk.delta.type == "text_delta" and not chunk.replayed:
                yield chunk.delta.text


class BetaMessageStreamManager(Generic[ResponseFormatT]):
    """Wrapper over MessageStream that is returned by `.stream()`.

    ```py
    with client.beta.messages.stream(...) as stream:
        for chunk in stream:
            ...
    ```
    """

    def __init__(
        self,
        api_request: Callable[[], Stream[BetaRawMessageStreamEvent]],
        *,
        output_format: ResponseFormatT | NotGiven,
    ) -> None:
        self.__stream: BetaMessageStream[ResponseFormatT] | None = None
        self.__api_request = api_request
        self.__output_format = output_format

    def __enter__(self) -> BetaMessageStream[ResponseFormatT]:
        raw_stream = self.__api_request()
        self.__stream = BetaMessageStream(raw_stream, output_format=self.__output_format)
        return self.__stream

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self.__stream is not None:
            self.__stream.close()


class BetaAsyncMessageStream(Generic[ResponseFormatT]):
    @cached_property
    def text_stream(self) -> AsyncIterator[str]:
        """Async iterator over just the text deltas in the stream.

        ```py
        async for text in stream.text_stream:
            print(text, end="", flush=True)
        print()
        ```
        """
        # made on first use, as a generator that is never started would keep the stream in a reference cycle
        return self.__stream_text__()

    def __init__(
        self,
        raw_stream: AsyncStream[BetaRawMessageStreamEvent],
        output_format: ResponseFormatT | NotGiven,
    ) -> None:
        self._raw_stream = raw_stream
        self._iterator = self.__stream__()
        self._message_complete = False
        self._completed_blocks = 0
        self.__final_message_snapshot: ParsedBetaMessage[ResponseFormatT] | None = None
        self.__json_bufs: dict[int, bytes] = {}
        self.__output_format = output_format
        share_message_snapshot(raw_stream, self._current_snapshot_or_none)

    @property
    def response(self) -> httpx2.Response:
        return self._raw_stream.response

    @property
    def request_id(self) -> str | None:
        return self.response.headers.get("request-id")  # type: ignore[no-any-return]

    @property
    def workspace_id(self) -> str | None:
        return self.response.headers.get("anthropic-workspace-id")  # type: ignore[no-any-return]

    async def __anext__(self) -> ParsedBetaMessageStreamEvent[ResponseFormatT]:
        return await self._iterator.__anext__()

    async def __aiter__(self) -> AsyncIterator[ParsedBetaMessageStreamEvent[ResponseFormatT]]:
        async for item in self._iterator:
            yield item

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.close()

    async def close(self) -> None:
        """
        Close the response and release the connection.

        Automatically called if the response body is read to completion.
        """
        await self._raw_stream.close()

    async def get_final_message(self) -> ParsedBetaMessage[ResponseFormatT]:
        """Waits until the stream has been read to completion and returns
        the accumulated `Message` object.
        """
        await self.until_done()
        assert self.__final_message_snapshot is not None
        return self.__final_message_snapshot

    async def get_final_text(self) -> str:
        """Returns all `text` content blocks concatenated together.

        > [!NOTE]
        > Currently the API will only respond with a single content block.

        Will raise an error if no `text` content blocks were returned.
        """
        message = await self.get_final_message()
        text_blocks: list[str] = []
        for block in message.content:
            if block.type == "text":
                text_blocks.append(block.text)

        if not text_blocks:
            raise RuntimeError(
                f".get_final_text() can only be called when the API returns a `text` content block.\nThe API returned {','.join([b.type for b in message.content])} content block type(s) that you can access by calling get_final_message().content"
            )

        return "".join(text_blocks)

    async def until_done(self) -> None:
        """Waits until the stream has been consumed"""
        await consume_async_iterator(self)

    @property
    def current_message_snapshot(self) -> ParsedBetaMessage[ResponseFormatT]:
        assert self.__final_message_snapshot is not None
        return self.__final_message_snapshot

    def _current_snapshot_or_none(self) -> ParsedBetaMessage[ResponseFormatT] | None:
        return self.__final_message_snapshot

    async def __stream__(self) -> AsyncIterator[ParsedBetaMessageStreamEvent[ResponseFormatT]]:
        request_headers: httpx2.Headers | None = None
        async for sse_event in self._raw_stream:
            if self.__final_message_snapshot is None and sse_event.type != "message_start":
                yield cast("ParsedBetaMessageStreamEvent[ResponseFormatT]", sse_event)
                continue

            try:
                if request_headers is None:
                    request_headers = beta_request_headers(self.response.request)
                self.__final_message_snapshot = accumulate_event(
                    event=sse_event,
                    current_snapshot=self.__final_message_snapshot,
                    json_bufs=self.__json_bufs,
                    request_headers=request_headers,
                    output_format=self.__output_format,
                )
            except Exception:
                withhold_message_snapshot(self._raw_stream)
                raise
            if sse_event.type == "content_block_stop":
                self._completed_blocks = len(self.current_message_snapshot.content)
            elif sse_event.type == "message_stop":
                self._message_complete = True

            events_to_fire = build_events(event=sse_event, message_snapshot=self.current_message_snapshot)
            for event in events_to_fire:
                yield event

    async def __stream_text__(self) -> AsyncIterator[str]:
        async for chunk in self:
            if chunk.type == "content_block_delta" and chunk.delta.type == "text_delta" and not chunk.replayed:
                yield chunk.delta.text


class BetaAsyncMessageStreamManager(Generic[ResponseFormatT]):
    """Wrapper over BetaAsyncMessageStream that is returned by `.stream()`
    so that an async context manager can be used without `await`ing the
    original client call.

    ```py
    async with client.beta.messages.stream(...) as stream:
        async for chunk in stream:
            ...
    ```
    """

    def __init__(
        self,
        api_request: Awaitable[AsyncStream[BetaRawMessageStreamEvent]],
        *,
        output_format: ResponseFormatT | NotGiven = not_given,
    ) -> None:
        self.__stream: BetaAsyncMessageStream[ResponseFormatT] | None = None
        self.__api_request = api_request
        self.__output_format = output_format

    async def __aenter__(self) -> BetaAsyncMessageStream[ResponseFormatT]:
        raw_stream = await self.__api_request
        self.__stream = BetaAsyncMessageStream(raw_stream, output_format=self.__output_format)
        return self.__stream

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self.__stream is not None:
            await self.__stream.close()


def build_events(
    *,
    event: BetaRawMessageStreamEvent,
    message_snapshot: ParsedBetaMessage[ResponseFormatT],
) -> list[ParsedBetaMessageStreamEvent[ResponseFormatT]]:
    events_to_fire: list[ParsedBetaMessageStreamEvent[ResponseFormatT]] = []

    if event.type == "message_start":
        events_to_fire.append(event)
    elif event.type == "message_delta":
        events_to_fire.append(event)
    elif event.type == "message_stop":
        events_to_fire.append(
            build(ParsedBetaMessageStopEvent[ResponseFormatT], type="message_stop", message=message_snapshot)
        )
    elif event.type == "content_block_start":
        events_to_fire.append(event)
    elif event.type == "content_block_delta":
        events_to_fire.append(event)

        content_block = message_snapshot.content[event.index]
        if event.delta.type == "text_delta":
            if content_block.type == "text":
                events_to_fire.append(
                    build(
                        ParsedBetaTextEvent,
                        type="text",
                        text=event.delta.text,
                        snapshot=content_block.text,
                        replayed=event.replayed,
                    )
                )
        elif event.delta.type == "input_json_delta":
            if isinstance(content_block, TRACKS_TOOL_INPUT):
                events_to_fire.append(
                    build(
                        BetaInputJsonEvent,
                        type="input_json",
                        partial_json=event.delta.partial_json,
                        snapshot=content_block.input,
                        replayed=event.replayed,
                    )
                )
        elif event.delta.type == "citations_delta":
            if content_block.type == "text":
                events_to_fire.append(
                    build(
                        BetaCitationEvent,
                        type="citation",
                        citation=event.delta.citation,
                        # a copy, so citations accumulated later don't show up in this event's snapshot
                        snapshot=list(content_block.citations or []),
                        replayed=event.replayed,
                    )
                )
        elif event.delta.type == "thinking_delta":
            if content_block.type == "thinking":
                events_to_fire.append(
                    build(
                        BetaThinkingEvent,
                        type="thinking",
                        thinking=event.delta.thinking,
                        snapshot=content_block.thinking,
                        replayed=event.replayed,
                    )
                )
        elif event.delta.type == "signature_delta":
            if content_block.type == "thinking":
                events_to_fire.append(
                    build(
                        BetaSignatureEvent,
                        type="signature",
                        signature=content_block.signature,
                    )
                )
            pass
        elif event.delta.type == "compaction_delta":
            if content_block.type == "compaction":
                events_to_fire.append(
                    build(
                        BetaCompactionEvent,
                        type="compaction",
                        content=content_block.content,
                        encrypted_content=content_block.encrypted_content,
                    )
                )
        else:
            # we only want exhaustive checking for linters, not at runtime
            if TYPE_CHECKING:  # type: ignore[unreachable]
                assert_never(event.delta)
    elif event.type == "content_block_stop":
        blocks = (
            (message_snapshot.incomplete_content or []) if event.incomplete else [message_snapshot.content[event.index]]
        )
        for block in blocks:
            events_to_fire.append(
                build(
                    ParsedBetaContentBlockStopEvent[ResponseFormatT],
                    type="content_block_stop",
                    index=event.index,
                    content_block=block,
                    incomplete=event.incomplete,
                )
            )
    else:
        events_to_fire.append(cast("ParsedBetaMessageStreamEvent[ResponseFormatT]", event))

    return events_to_fire


def beta_request_headers(request: httpx2.Request) -> httpx2.Headers:
    if "anthropic-beta" in request.headers:
        return request.headers

    # Bedrock carries betas in the body's `anthropic_beta` array rather than the header
    try:
        content = request.content
        body: object = json.loads(content) if b'"anthropic_beta"' in content else None
    except Exception:
        return request.headers
    betas = body.get("anthropic_beta") if is_dict(body) else None
    if not is_list(betas):
        return request.headers

    headers = request.headers.copy()
    headers["anthropic-beta"] = ",".join(beta for beta in betas if isinstance(beta, str))
    return headers


TRACKS_TOOL_INPUT = (
    BetaToolUseBlock,
    BetaServerToolUseBlock,
    BetaMCPToolUseBlock,
)


def accumulate_event(
    *,
    event: BetaRawMessageStreamEvent,
    current_snapshot: ParsedBetaMessage[ResponseFormatT] | None,
    json_bufs: dict[int, bytes],
    request_headers: httpx2.Headers,
    output_format: ResponseFormatT | NotGiven = not_given,
) -> ParsedBetaMessage[ResponseFormatT]:
    if not isinstance(cast(Any, event), BaseModel):
        event = cast(  # pyright: ignore[reportUnnecessaryCast]
            BetaRawMessageStreamEvent,
            construct_type_unchecked(
                type_=cast(Type[BetaRawMessageStreamEvent], BetaRawMessageStreamEvent),
                value=event,
            ),
        )
        if not isinstance(cast(Any, event), BaseModel):
            raise TypeError(
                f"Unexpected event runtime type, after deserialising twice - {event} - {builtins.type(event)}"
            )

    if current_snapshot is None:
        if event.type == "message_start":
            return cast(
                "ParsedBetaMessage[ResponseFormatT]", ParsedBetaMessage.construct(**cast(Any, event.message.to_dict()))
            )

        raise RuntimeError(f'Unexpected event order, got {event.type} before "message_start"')

    if event.type == "content_block_start":
        if current_snapshot.incomplete_content:
            current_snapshot.incomplete_content = []
        current_snapshot.content.append(
            cast(
                Any,  # Pydantic does not support generic unions at runtime
                construct_type(type_=ParsedBetaContentBlock, value=event.content_block.to_dict()),
            ),
        )
        if event.content_block.type == "fallback":
            # the final hop's fallback block names the model that served the response —
            # keeps the snapshot consistent with the relabeled non-streaming message
            current_snapshot.model = event.content_block.to.model
    elif event.type == "content_block_delta":
        content = current_snapshot.content[event.index]
        if event.delta.type == "text_delta":
            if content.type == "text":
                content.text += event.delta.text
        elif event.delta.type == "input_json_delta":
            if isinstance(content, TRACKS_TOOL_INPUT):
                from jiter import from_json

                json_buf = json_bufs.get(event.index, b"")
                json_buf += bytes(event.delta.partial_json, "utf-8")

                if json_buf:
                    try:
                        anthropic_beta = request_headers.get("anthropic-beta", "") if request_headers else ""

                        if "fine-grained-tool-streaming-2025-05-14" in anthropic_beta:
                            content.input = from_json(json_buf, partial_mode="trailing-strings")
                        else:
                            content.input = from_json(json_buf, partial_mode=True)
                    except ValueError as e:
                        raise ValueError(
                            f"Unable to parse tool parameter JSON from model. Please retry your request or adjust your prompt. Error: {e}. JSON: {json_buf.decode('utf-8')}"
                        ) from e

                json_bufs[event.index] = json_buf
        elif event.delta.type == "citations_delta":
            if content.type == "text":
                if not content.citations:
                    content.citations = [event.delta.citation]
                else:
                    content.citations.append(event.delta.citation)
        elif event.delta.type == "thinking_delta":
            if content.type == "thinking":
                content.thinking += event.delta.thinking
        elif event.delta.type == "signature_delta":
            if content.type == "thinking":
                content.signature = event.delta.signature
        elif event.delta.type == "compaction_delta":
            if content.type == "compaction":
                content.content = event.delta.content
                content.encrypted_content = event.delta.encrypted_content
        else:
            # we only want exhaustive checking for linters, not at runtime
            if TYPE_CHECKING:  # type: ignore[unreachable]
                assert_never(event.delta)
    elif event.type == "content_block_stop":
        content_block = current_snapshot.content[event.index]
        if event.incomplete:
            del current_snapshot.content[event.index]
            incomplete = to_incomplete_content(content_block.to_dict(), json_bufs.pop(event.index, b"").decode())
            current_snapshot.incomplete_content = construct_type_unchecked(
                type_=list[BetaIncompleteContentBlock], value=incomplete
            )
        elif content_block.type == "text" and is_given(output_format):
            content_block.parsed_output = parse_text(content_block.text, output_format)
    elif event.type == "message_delta":
        current_snapshot.stop_reason = event.delta.stop_reason
        current_snapshot.stop_sequence = event.delta.stop_sequence
        current_snapshot.stop_details = event.delta.stop_details
        if event.delta.container is not None:
            current_snapshot.container = event.delta.container
        if event.context_management is not None:
            current_snapshot.context_management = event.context_management
        # only sent on `message_delta` after a mid-stream fallback, in which case it
        # replaces the `message_start` value; otherwise that value must survive
        if event.input_transformations is not None:
            current_snapshot.input_transformations = event.input_transformations

        # `message_start` may omit `usage` (the streaming docs' thinking example does), and
        # `construct()` fills the missing field with `None`. Seed it from the first delta that
        # carries usage, and let a stream that never carries it finish with `usage=None`
        # rather than raising an `AttributeError` mid-stream.
        delta_usage = cast("BetaMessageDeltaUsage | None", event.usage)
        if delta_usage is not None:
            snapshot_usage = cast("BetaUsage | None", current_snapshot.usage)
            if snapshot_usage is None:
                snapshot_usage = BetaUsage.construct(**cast(Any, delta_usage.to_dict()))
                current_snapshot.usage = snapshot_usage

            snapshot_usage.output_tokens = delta_usage.output_tokens

            # Usage counts on a message_delta are cumulative totals, so they overwrite rather
            # than add; optional ones are omitted when not applicable, in which case the
            # message_start value must survive.
            if delta_usage.input_tokens is not None:
                snapshot_usage.input_tokens = delta_usage.input_tokens
            if delta_usage.cache_creation_input_tokens is not None:
                snapshot_usage.cache_creation_input_tokens = delta_usage.cache_creation_input_tokens
            if delta_usage.cache_read_input_tokens is not None:
                snapshot_usage.cache_read_input_tokens = delta_usage.cache_read_input_tokens
            if delta_usage.server_tool_use is not None:
                snapshot_usage.server_tool_use = delta_usage.server_tool_use
            if delta_usage.output_tokens_details is not None:
                snapshot_usage.output_tokens_details = delta_usage.output_tokens_details
            if delta_usage.iterations is not None:
                snapshot_usage.iterations = delta_usage.iterations
            if delta_usage.fallback_credit is not None:
                snapshot_usage.fallback_credit = delta_usage.fallback_credit

    return current_snapshot
