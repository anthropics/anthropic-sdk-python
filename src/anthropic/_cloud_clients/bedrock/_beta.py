from __future__ import annotations

from typing_extensions import override

from ..._compat import cached_property
from ._beta_messages import (
    Messages,
    AsyncMessages,
    MessagesWithRawResponse,
    AsyncMessagesWithRawResponse,
    MessagesWithStreamingResponse,
    AsyncMessagesWithStreamingResponse,
)
from ...resources.beta.bedrock import (
    Bedrock,
    AsyncBedrock,
    BedrockWithRawResponse,
    AsyncBedrockWithRawResponse,
    BedrockWithStreamingResponse,
    AsyncBedrockWithStreamingResponse,
)

__all__ = ["Beta", "AsyncBeta"]


class Beta(Bedrock):
    @cached_property
    def messages(self) -> Messages:
        return Messages(self._client)

    @cached_property
    @override
    def with_raw_response(self) -> BetaWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return the
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/cli-sdks-libraries/sdks/python#accessing-raw-response-data-for-example-headers
        """
        return BetaWithRawResponse(self)

    @cached_property
    @override
    def with_streaming_response(self) -> BetaWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/cli-sdks-libraries/sdks/python#streaming-response-body
        """
        return BetaWithStreamingResponse(self)


class AsyncBeta(AsyncBedrock):
    @cached_property
    def messages(self) -> AsyncMessages:
        return AsyncMessages(self._client)

    @cached_property
    @override
    def with_raw_response(self) -> AsyncBetaWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return the
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/cli-sdks-libraries/sdks/python#accessing-raw-response-data-for-example-headers
        """
        return AsyncBetaWithRawResponse(self)

    @cached_property
    @override
    def with_streaming_response(self) -> AsyncBetaWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/cli-sdks-libraries/sdks/python#streaming-response-body
        """
        return AsyncBetaWithStreamingResponse(self)


class BetaWithRawResponse(BedrockWithRawResponse):
    def __init__(self, beta: Beta) -> None:
        super().__init__(beta)
        self._beta = beta

    @cached_property
    def messages(self) -> MessagesWithRawResponse:
        return MessagesWithRawResponse(self._beta.messages)


class AsyncBetaWithRawResponse(AsyncBedrockWithRawResponse):
    def __init__(self, beta: AsyncBeta) -> None:
        super().__init__(beta)
        self._beta = beta

    @cached_property
    def messages(self) -> AsyncMessagesWithRawResponse:
        return AsyncMessagesWithRawResponse(self._beta.messages)


class BetaWithStreamingResponse(BedrockWithStreamingResponse):
    def __init__(self, beta: Beta) -> None:
        super().__init__(beta)
        self._beta = beta

    @cached_property
    def messages(self) -> MessagesWithStreamingResponse:
        return MessagesWithStreamingResponse(self._beta.messages)


class AsyncBetaWithStreamingResponse(AsyncBedrockWithStreamingResponse):
    def __init__(self, beta: AsyncBeta) -> None:
        super().__init__(beta)
        self._beta = beta

    @cached_property
    def messages(self) -> AsyncMessagesWithStreamingResponse:
        return AsyncMessagesWithStreamingResponse(self._beta.messages)
