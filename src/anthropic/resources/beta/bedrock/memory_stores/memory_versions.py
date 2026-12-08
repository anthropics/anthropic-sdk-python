from __future__ import annotations

from typing import List, Union
from datetime import datetime
from itertools import chain

import httpx2

from ....._types import Body, Omit, Query, Headers, NotGiven, omit, not_given
from ....._utils import is_given, path_template, strip_not_given
from ....._compat import cached_property
from ....._resource import SyncAPIResource, AsyncAPIResource
from ....._response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from .....pagination import SyncPageCursor, AsyncPageCursor
from ....._base_client import AsyncPaginator, make_request_options
from .....types.beta.memory_stores import BetaManagedAgentsMemoryView, BetaManagedAgentsMemoryVersionOperation
from .....types.anthropic_beta_param import AnthropicBetaParam
from .....types.beta.memory_stores.beta_managed_agents_memory_view import BetaManagedAgentsMemoryView
from .....types.beta.memory_stores.beta_managed_agents_memory_version_operation import (
    BetaManagedAgentsMemoryVersionOperation,
)
from .....types.beta.bedrock.memory_stores.beta_managed_agents_bedrock_memory_version import (
    BetaManagedAgentsBedrockMemoryVersion,
)

__all__ = ["BedrockMemoryVersions", "AsyncBedrockMemoryVersions"]


class BedrockMemoryVersions(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> BedrockMemoryVersionsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return BedrockMemoryVersionsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> BedrockMemoryVersionsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return BedrockMemoryVersionsWithStreamingResponse(self)

    def retrieve(
        self,
        memory_version_id: str,
        *,
        memory_store_id: str,
        view: BetaManagedAgentsMemoryView | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockMemoryVersion:
        """
        Retrieve a Memory Version

        Args:
          memory_store_id: The ID of the memory store that holds the version (`memstore_...`).

          memory_version_id: The ID of the memory version to retrieve (`memver_...`).

          view: Whether a `memory` or `memory_version` in the response includes its `content`.
              Defaults to `full` on retrieve operations and to `basic` on list, create, and
              update operations.

              With `full`, list operations return at most 20 items per page.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not memory_store_id:
            raise ValueError(f"Expected a non-empty value for `memory_store_id` but received {memory_store_id!r}")
        if not memory_version_id:
            raise ValueError(f"Expected a non-empty value for `memory_version_id` but received {memory_version_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["managed-agents-2026-04-01"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "managed-agents-2026-04-01", **(extra_headers or {})}
        return self._get(
            path_template(
                "/v1/memory_stores/{memory_store_id}/memory_versions/{memory_version_id}",
                memory_store_id=memory_store_id,
                memory_version_id=memory_version_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={"view": view},
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.memory_stores.memory_versions.retrieve",
                span_route="/v1/memory_stores/{memory_store_id}/memory_versions/{memory_version_id}",
                span_attributes={
                    "gen_ai.memory.store.id": memory_store_id,
                    "anthropic.memory_store.memory_version.id": memory_version_id,
                },
            ),
            cast_to=BetaManagedAgentsBedrockMemoryVersion,
        )

    def list(
        self,
        memory_store_id: str,
        *,
        created_at_gte: Union[str, datetime] | Omit = omit,
        created_at_lte: Union[str, datetime] | Omit = omit,
        created_by_me: bool | Omit = omit,
        limit: int | Omit = omit,
        memory_id: str | Omit = omit,
        operation: BetaManagedAgentsMemoryVersionOperation | Omit = omit,
        page: str | Omit = omit,
        session_id: str | Omit = omit,
        session_thread_id: str | Omit = omit,
        tool_use_id: str | Omit = omit,
        view: BetaManagedAgentsMemoryView | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> SyncPageCursor[BetaManagedAgentsBedrockMemoryVersion]:
        """
        List Memory Versions

        Args:
          memory_store_id: The ID of the memory store whose version history to list (`memstore_...`).

          created_at_gte: Return versions created at or after this time (inclusive).

          created_at_lte: Return versions created at or before this time (inclusive).

          created_by_me:
              When true, returns only versions that the caller wrote through the API. Default:
              false.

          limit: The maximum number of versions to return per page, from 1 to 100. Defaults
              to 20. With `view=full`, a page holds at most 20 versions.

          memory_id: Return only versions of the memory with this ID (`mem_...`). The filter follows
              renames and still works after the memory is deleted.

          operation: Return only versions that record this kind of change.

          page: Opaque pagination cursor from a previous response.

          session_id: Return only versions that an agent of the session with this ID wrote.

          session_thread_id: Return only versions that the agent of the thread with this ID wrote.

          tool_use_id: Return only the version that the tool call with this `agent.tool_use` event ID
              appended, if it appended one.

          view: Whether a `memory` or `memory_version` in the response includes its `content`.
              Defaults to `full` on retrieve operations and to `basic` on list, create, and
              update operations.

              With `full`, list operations return at most 20 items per page.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not memory_store_id:
            raise ValueError(f"Expected a non-empty value for `memory_store_id` but received {memory_store_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["managed-agents-2026-04-01"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "managed-agents-2026-04-01", **(extra_headers or {})}
        return self._get_api_list(
            path_template("/v1/memory_stores/{memory_store_id}/memory_versions", memory_store_id=memory_store_id),
            page=SyncPageCursor[BetaManagedAgentsBedrockMemoryVersion],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "created_at[gte]": created_at_gte,
                    "created_at[lte]": created_at_lte,
                    "created_by_me": created_by_me,
                    "limit": limit,
                    "memory_id": memory_id,
                    "operation": operation,
                    "page": page,
                    "session_id": session_id,
                    "session_thread_id": session_thread_id,
                    "tool_use_id": tool_use_id,
                    "view": view,
                },
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.memory_stores.memory_versions.list",
                span_route="/v1/memory_stores/{memory_store_id}/memory_versions",
                span_attributes={"gen_ai.memory.store.id": memory_store_id},
            ),
            model=BetaManagedAgentsBedrockMemoryVersion,
        )

    def redact(
        self,
        memory_version_id: str,
        *,
        memory_store_id: str,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockMemoryVersion:
        """
        Redact a Memory Version

        Args:
          memory_store_id: The ID of the memory store that holds the version (`memstore_...`).

          memory_version_id: The ID of the memory version to redact (`memver_...`).

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not memory_store_id:
            raise ValueError(f"Expected a non-empty value for `memory_store_id` but received {memory_store_id!r}")
        if not memory_version_id:
            raise ValueError(f"Expected a non-empty value for `memory_version_id` but received {memory_version_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["managed-agents-2026-04-01"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "managed-agents-2026-04-01", **(extra_headers or {})}
        return self._post(
            path_template(
                "/v1/memory_stores/{memory_store_id}/memory_versions/{memory_version_id}/redact",
                memory_store_id=memory_store_id,
                memory_version_id=memory_version_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.memory_stores.memory_versions.redact",
                span_route="/v1/memory_stores/{memory_store_id}/memory_versions/{memory_version_id}/redact",
                span_attributes={
                    "gen_ai.memory.store.id": memory_store_id,
                    "anthropic.memory_store.memory_version.id": memory_version_id,
                },
            ),
            cast_to=BetaManagedAgentsBedrockMemoryVersion,
        )


class AsyncBedrockMemoryVersions(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncBedrockMemoryVersionsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncBedrockMemoryVersionsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncBedrockMemoryVersionsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncBedrockMemoryVersionsWithStreamingResponse(self)

    async def retrieve(
        self,
        memory_version_id: str,
        *,
        memory_store_id: str,
        view: BetaManagedAgentsMemoryView | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockMemoryVersion:
        """
        Retrieve a Memory Version

        Args:
          memory_store_id: The ID of the memory store that holds the version (`memstore_...`).

          memory_version_id: The ID of the memory version to retrieve (`memver_...`).

          view: Whether a `memory` or `memory_version` in the response includes its `content`.
              Defaults to `full` on retrieve operations and to `basic` on list, create, and
              update operations.

              With `full`, list operations return at most 20 items per page.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not memory_store_id:
            raise ValueError(f"Expected a non-empty value for `memory_store_id` but received {memory_store_id!r}")
        if not memory_version_id:
            raise ValueError(f"Expected a non-empty value for `memory_version_id` but received {memory_version_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["managed-agents-2026-04-01"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "managed-agents-2026-04-01", **(extra_headers or {})}
        return await self._get(
            path_template(
                "/v1/memory_stores/{memory_store_id}/memory_versions/{memory_version_id}",
                memory_store_id=memory_store_id,
                memory_version_id=memory_version_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={"view": view},
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.memory_stores.memory_versions.retrieve",
                span_route="/v1/memory_stores/{memory_store_id}/memory_versions/{memory_version_id}",
                span_attributes={
                    "gen_ai.memory.store.id": memory_store_id,
                    "anthropic.memory_store.memory_version.id": memory_version_id,
                },
            ),
            cast_to=BetaManagedAgentsBedrockMemoryVersion,
        )

    def list(
        self,
        memory_store_id: str,
        *,
        created_at_gte: Union[str, datetime] | Omit = omit,
        created_at_lte: Union[str, datetime] | Omit = omit,
        created_by_me: bool | Omit = omit,
        limit: int | Omit = omit,
        memory_id: str | Omit = omit,
        operation: BetaManagedAgentsMemoryVersionOperation | Omit = omit,
        page: str | Omit = omit,
        session_id: str | Omit = omit,
        session_thread_id: str | Omit = omit,
        tool_use_id: str | Omit = omit,
        view: BetaManagedAgentsMemoryView | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncPaginator[BetaManagedAgentsBedrockMemoryVersion, AsyncPageCursor[BetaManagedAgentsBedrockMemoryVersion]]:
        """
        List Memory Versions

        Args:
          memory_store_id: The ID of the memory store whose version history to list (`memstore_...`).

          created_at_gte: Return versions created at or after this time (inclusive).

          created_at_lte: Return versions created at or before this time (inclusive).

          created_by_me:
              When true, returns only versions that the caller wrote through the API. Default:
              false.

          limit: The maximum number of versions to return per page, from 1 to 100. Defaults
              to 20. With `view=full`, a page holds at most 20 versions.

          memory_id: Return only versions of the memory with this ID (`mem_...`). The filter follows
              renames and still works after the memory is deleted.

          operation: Return only versions that record this kind of change.

          page: Opaque pagination cursor from a previous response.

          session_id: Return only versions that an agent of the session with this ID wrote.

          session_thread_id: Return only versions that the agent of the thread with this ID wrote.

          tool_use_id: Return only the version that the tool call with this `agent.tool_use` event ID
              appended, if it appended one.

          view: Whether a `memory` or `memory_version` in the response includes its `content`.
              Defaults to `full` on retrieve operations and to `basic` on list, create, and
              update operations.

              With `full`, list operations return at most 20 items per page.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not memory_store_id:
            raise ValueError(f"Expected a non-empty value for `memory_store_id` but received {memory_store_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["managed-agents-2026-04-01"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "managed-agents-2026-04-01", **(extra_headers or {})}
        return self._get_api_list(
            path_template("/v1/memory_stores/{memory_store_id}/memory_versions", memory_store_id=memory_store_id),
            page=AsyncPageCursor[BetaManagedAgentsBedrockMemoryVersion],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "created_at[gte]": created_at_gte,
                    "created_at[lte]": created_at_lte,
                    "created_by_me": created_by_me,
                    "limit": limit,
                    "memory_id": memory_id,
                    "operation": operation,
                    "page": page,
                    "session_id": session_id,
                    "session_thread_id": session_thread_id,
                    "tool_use_id": tool_use_id,
                    "view": view,
                },
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.memory_stores.memory_versions.list",
                span_route="/v1/memory_stores/{memory_store_id}/memory_versions",
                span_attributes={"gen_ai.memory.store.id": memory_store_id},
            ),
            model=BetaManagedAgentsBedrockMemoryVersion,
        )

    async def redact(
        self,
        memory_version_id: str,
        *,
        memory_store_id: str,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockMemoryVersion:
        """
        Redact a Memory Version

        Args:
          memory_store_id: The ID of the memory store that holds the version (`memstore_...`).

          memory_version_id: The ID of the memory version to redact (`memver_...`).

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not memory_store_id:
            raise ValueError(f"Expected a non-empty value for `memory_store_id` but received {memory_store_id!r}")
        if not memory_version_id:
            raise ValueError(f"Expected a non-empty value for `memory_version_id` but received {memory_version_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["managed-agents-2026-04-01"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "managed-agents-2026-04-01", **(extra_headers or {})}
        return await self._post(
            path_template(
                "/v1/memory_stores/{memory_store_id}/memory_versions/{memory_version_id}/redact",
                memory_store_id=memory_store_id,
                memory_version_id=memory_version_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.memory_stores.memory_versions.redact",
                span_route="/v1/memory_stores/{memory_store_id}/memory_versions/{memory_version_id}/redact",
                span_attributes={
                    "gen_ai.memory.store.id": memory_store_id,
                    "anthropic.memory_store.memory_version.id": memory_version_id,
                },
            ),
            cast_to=BetaManagedAgentsBedrockMemoryVersion,
        )


class BedrockMemoryVersionsWithRawResponse:
    def __init__(self, memory_versions: BedrockMemoryVersions) -> None:
        self._memory_versions = memory_versions

        self.retrieve = to_raw_response_wrapper(
            memory_versions.retrieve,
        )
        self.list = to_raw_response_wrapper(
            memory_versions.list,
        )
        self.redact = to_raw_response_wrapper(
            memory_versions.redact,
        )


class AsyncBedrockMemoryVersionsWithRawResponse:
    def __init__(self, memory_versions: AsyncBedrockMemoryVersions) -> None:
        self._memory_versions = memory_versions

        self.retrieve = async_to_raw_response_wrapper(
            memory_versions.retrieve,
        )
        self.list = async_to_raw_response_wrapper(
            memory_versions.list,
        )
        self.redact = async_to_raw_response_wrapper(
            memory_versions.redact,
        )


class BedrockMemoryVersionsWithStreamingResponse:
    def __init__(self, memory_versions: BedrockMemoryVersions) -> None:
        self._memory_versions = memory_versions

        self.retrieve = to_streamed_response_wrapper(
            memory_versions.retrieve,
        )
        self.list = to_streamed_response_wrapper(
            memory_versions.list,
        )
        self.redact = to_streamed_response_wrapper(
            memory_versions.redact,
        )


class AsyncBedrockMemoryVersionsWithStreamingResponse:
    def __init__(self, memory_versions: AsyncBedrockMemoryVersions) -> None:
        self._memory_versions = memory_versions

        self.retrieve = async_to_streamed_response_wrapper(
            memory_versions.retrieve,
        )
        self.list = async_to_streamed_response_wrapper(
            memory_versions.list,
        )
        self.redact = async_to_streamed_response_wrapper(
            memory_versions.redact,
        )
