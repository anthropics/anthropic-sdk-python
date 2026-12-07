from __future__ import annotations

from ...._compat import cached_property
from ...._resource import SyncAPIResource, AsyncAPIResource
from .agents.agents import (
    BedrockAgents,
    AsyncBedrockAgents,
    BedrockAgentsWithRawResponse,
    AsyncBedrockAgentsWithRawResponse,
    BedrockAgentsWithStreamingResponse,
    AsyncBedrockAgentsWithStreamingResponse,
)
from .sessions.sessions import (
    BedrockSessions,
    AsyncBedrockSessions,
    BedrockSessionsWithRawResponse,
    AsyncBedrockSessionsWithRawResponse,
    BedrockSessionsWithStreamingResponse,
    AsyncBedrockSessionsWithStreamingResponse,
)
from .memory_stores.memory_stores import (
    BedrockMemoryStores,
    AsyncBedrockMemoryStores,
    BedrockMemoryStoresWithRawResponse,
    AsyncBedrockMemoryStoresWithRawResponse,
    BedrockMemoryStoresWithStreamingResponse,
    AsyncBedrockMemoryStoresWithStreamingResponse,
)

__all__ = ["Bedrock", "AsyncBedrock"]


class Bedrock(SyncAPIResource):
    @cached_property
    def agents(self) -> BedrockAgents:
        return BedrockAgents(self._client)

    @cached_property
    def sessions(self) -> BedrockSessions:
        return BedrockSessions(self._client)

    @cached_property
    def memory_stores(self) -> BedrockMemoryStores:
        return BedrockMemoryStores(self._client)

    @cached_property
    def with_raw_response(self) -> BedrockWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return BedrockWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> BedrockWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return BedrockWithStreamingResponse(self)


class AsyncBedrock(AsyncAPIResource):
    @cached_property
    def agents(self) -> AsyncBedrockAgents:
        return AsyncBedrockAgents(self._client)

    @cached_property
    def sessions(self) -> AsyncBedrockSessions:
        return AsyncBedrockSessions(self._client)

    @cached_property
    def memory_stores(self) -> AsyncBedrockMemoryStores:
        return AsyncBedrockMemoryStores(self._client)

    @cached_property
    def with_raw_response(self) -> AsyncBedrockWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncBedrockWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncBedrockWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncBedrockWithStreamingResponse(self)


class BedrockWithRawResponse:
    def __init__(self, bedrock: Bedrock) -> None:
        self._bedrock = bedrock

    @cached_property
    def agents(self) -> BedrockAgentsWithRawResponse:
        return BedrockAgentsWithRawResponse(self._bedrock.agents)

    @cached_property
    def sessions(self) -> BedrockSessionsWithRawResponse:
        return BedrockSessionsWithRawResponse(self._bedrock.sessions)

    @cached_property
    def memory_stores(self) -> BedrockMemoryStoresWithRawResponse:
        return BedrockMemoryStoresWithRawResponse(self._bedrock.memory_stores)


class AsyncBedrockWithRawResponse:
    def __init__(self, bedrock: AsyncBedrock) -> None:
        self._bedrock = bedrock

    @cached_property
    def agents(self) -> AsyncBedrockAgentsWithRawResponse:
        return AsyncBedrockAgentsWithRawResponse(self._bedrock.agents)

    @cached_property
    def sessions(self) -> AsyncBedrockSessionsWithRawResponse:
        return AsyncBedrockSessionsWithRawResponse(self._bedrock.sessions)

    @cached_property
    def memory_stores(self) -> AsyncBedrockMemoryStoresWithRawResponse:
        return AsyncBedrockMemoryStoresWithRawResponse(self._bedrock.memory_stores)


class BedrockWithStreamingResponse:
    def __init__(self, bedrock: Bedrock) -> None:
        self._bedrock = bedrock

    @cached_property
    def agents(self) -> BedrockAgentsWithStreamingResponse:
        return BedrockAgentsWithStreamingResponse(self._bedrock.agents)

    @cached_property
    def sessions(self) -> BedrockSessionsWithStreamingResponse:
        return BedrockSessionsWithStreamingResponse(self._bedrock.sessions)

    @cached_property
    def memory_stores(self) -> BedrockMemoryStoresWithStreamingResponse:
        return BedrockMemoryStoresWithStreamingResponse(self._bedrock.memory_stores)


class AsyncBedrockWithStreamingResponse:
    def __init__(self, bedrock: AsyncBedrock) -> None:
        self._bedrock = bedrock

    @cached_property
    def agents(self) -> AsyncBedrockAgentsWithStreamingResponse:
        return AsyncBedrockAgentsWithStreamingResponse(self._bedrock.agents)

    @cached_property
    def sessions(self) -> AsyncBedrockSessionsWithStreamingResponse:
        return AsyncBedrockSessionsWithStreamingResponse(self._bedrock.sessions)

    @cached_property
    def memory_stores(self) -> AsyncBedrockMemoryStoresWithStreamingResponse:
        return AsyncBedrockMemoryStoresWithStreamingResponse(self._bedrock.memory_stores)
