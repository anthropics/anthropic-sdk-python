from __future__ import annotations

from typing import Dict, List, Union, Optional
from datetime import datetime
from itertools import chain

import httpx2

from .memories import (
    BedrockMemories,
    AsyncBedrockMemories,
    BedrockMemoriesWithRawResponse,
    AsyncBedrockMemoriesWithRawResponse,
    BedrockMemoriesWithStreamingResponse,
    AsyncBedrockMemoriesWithStreamingResponse,
)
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
from .memory_versions import (
    BedrockMemoryVersions,
    AsyncBedrockMemoryVersions,
    BedrockMemoryVersionsWithRawResponse,
    AsyncBedrockMemoryVersionsWithRawResponse,
    BedrockMemoryVersionsWithStreamingResponse,
    AsyncBedrockMemoryVersionsWithStreamingResponse,
)
from ....._base_client import AsyncPaginator, make_request_options
from .....types.anthropic_beta_param import AnthropicBetaParam
from .....types.beta.beta_managed_agents_deleted_memory_store import BetaManagedAgentsDeletedMemoryStore
from .....types.beta.bedrock.beta_managed_agents_bedrock_memory_store import BetaManagedAgentsBedrockMemoryStore
from .....types.beta.bedrock.beta_managed_agents_bedrock_memory_store_list_item import (
    BetaManagedAgentsBedrockMemoryStoreListItem,
)
from .....types.beta.bedrock.beta_managed_agents_managed_memory_store_backend_param import (
    BetaManagedAgentsManagedMemoryStoreBackendParam,
)

__all__ = ["BedrockMemoryStores", "AsyncBedrockMemoryStores"]


class BedrockMemoryStores(SyncAPIResource):
    @cached_property
    def memories(self) -> BedrockMemories:
        return BedrockMemories(self._client)

    @cached_property
    def memory_versions(self) -> BedrockMemoryVersions:
        return BedrockMemoryVersions(self._client)

    @cached_property
    def with_raw_response(self) -> BedrockMemoryStoresWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return BedrockMemoryStoresWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> BedrockMemoryStoresWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return BedrockMemoryStoresWithStreamingResponse(self)

    def create(
        self,
        *,
        name: str,
        backend: Optional[BetaManagedAgentsManagedMemoryStoreBackendParam] | Omit = omit,
        description: str | Omit = omit,
        metadata: Dict[str, str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockMemoryStore:
        """
        Create a Memory Store

        Args:
          name: The name of the memory store, 1 to 255 characters long, without control
              characters. Names don't have to be unique. Shown to the agent in sessions that
              attach the store.

          backend: Where the store's memories are kept. Omitted and null mean
              `{"type": "managed"}`. Can't be changed after create.

          description: Free-text description of what the store contains, up to 1,024 characters. Shown
              to the agent in sessions that attach the store, so word it to be useful to the
              agent.

          metadata: Key-value pairs for your own use. At most 16 pairs, keys up to 64 characters,
              values up to 512 characters.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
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
            "/v1/memory_stores",
            body={
                "name": name,
                "backend": backend,
                "description": description,
                "metadata": metadata,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.memory_stores.create",
                span_route="/v1/memory_stores",
                span_created_id="gen_ai.memory.store.id",
            ),
            cast_to=BetaManagedAgentsBedrockMemoryStore,
        )

    def retrieve(
        self,
        memory_store_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockMemoryStore:
        """
        Retrieve a Memory Store

        Args:
          memory_store_id: The ID of the memory store to retrieve (`memstore_...`).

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
        return self._get(
            path_template("/v1/memory_stores/{memory_store_id}", memory_store_id=memory_store_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.memory_stores.retrieve",
                span_route="/v1/memory_stores/{memory_store_id}",
                span_attributes={"gen_ai.memory.store.id": memory_store_id},
            ),
            cast_to=BetaManagedAgentsBedrockMemoryStore,
        )

    def update(
        self,
        memory_store_id: str,
        *,
        description: Optional[str] | Omit = omit,
        metadata: Optional[Dict[str, Optional[str]]] | Omit = omit,
        name: Optional[str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockMemoryStore:
        """
        Update a Memory Store

        Args:
          memory_store_id: The ID of the memory store to update (`memstore_...`). The request fails with
              HTTP status 400 if the store is archived.

          description: New description for the store, up to 1,024 characters. Pass an empty string to
              clear it.

          metadata: Changes to apply to the memory store's metadata. Keys you leave out keep their
              values.

              Set a key to a string to add or replace it, or to `null` to remove it. After the
              change, the metadata can hold at most 16 key-value pairs. Keys are 1 to 64
              characters long and values at most 512 characters.

          name: The new name of the memory store, 1 to 255 characters long, without control
              characters.

              Sessions created after the change use the new name for the store's directory
              under `/mnt/memory/`.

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
        return self._post(
            path_template("/v1/memory_stores/{memory_store_id}", memory_store_id=memory_store_id),
            body={
                "description": description,
                "metadata": metadata,
                "name": name,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.memory_stores.update",
                span_route="/v1/memory_stores/{memory_store_id}",
                span_attributes={"gen_ai.memory.store.id": memory_store_id},
            ),
            cast_to=BetaManagedAgentsBedrockMemoryStore,
        )

    def list(
        self,
        *,
        created_at_gte: Union[str, datetime] | Omit = omit,
        created_at_lte: Union[str, datetime] | Omit = omit,
        created_by_me: bool | Omit = omit,
        include_archived: bool | Omit = omit,
        limit: int | Omit = omit,
        page: str | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> SyncPageCursor[BetaManagedAgentsBedrockMemoryStoreListItem]:
        """
        List Memory Stores

        Args:
          created_at_gte: Return only memory stores created at or after this time (inclusive).

          created_at_lte: Return only memory stores created at or before this time.

          created_by_me: When true, returns only memory stores that the caller created. Default: false.

          include_archived: Include archived stores in results. Defaults to false.

          limit: Maximum number of stores to return per page. Default 20, maximum 100.

          page:
              Opaque pagination cursor from a previous response. It doesn't carry filters:
              resend them with every request.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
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
            "/v1/memory_stores",
            page=SyncPageCursor[BetaManagedAgentsBedrockMemoryStoreListItem],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "created_at[gte]": created_at_gte,
                    "created_at[lte]": created_at_lte,
                    "created_by_me": created_by_me,
                    "include_archived": include_archived,
                    "limit": limit,
                    "page": page,
                },
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.memory_stores.list",
                span_route="/v1/memory_stores",
            ),
            model=BetaManagedAgentsBedrockMemoryStoreListItem,
        )

    def delete(
        self,
        memory_store_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsDeletedMemoryStore:
        """
        Delete a Memory Store

        Args:
          memory_store_id: The ID of the memory store to delete (`memstore_...`). Deleting a store can't be
              undone, and no other store can take its ID.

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
        return self._delete(
            path_template("/v1/memory_stores/{memory_store_id}", memory_store_id=memory_store_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.memory_stores.delete",
                span_route="/v1/memory_stores/{memory_store_id}",
                span_attributes={"gen_ai.memory.store.id": memory_store_id},
            ),
            cast_to=BetaManagedAgentsDeletedMemoryStore,
        )

    def archive(
        self,
        memory_store_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockMemoryStore:
        """
        Archive a Memory Store

        Args:
          memory_store_id: The ID of the memory store to archive (`memstore_...`). Archiving can't be
              undone. Archiving a store that is already archived returns it unchanged.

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
        return self._post(
            path_template("/v1/memory_stores/{memory_store_id}/archive", memory_store_id=memory_store_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.memory_stores.archive",
                span_route="/v1/memory_stores/{memory_store_id}/archive",
                span_attributes={"gen_ai.memory.store.id": memory_store_id},
            ),
            cast_to=BetaManagedAgentsBedrockMemoryStore,
        )


class AsyncBedrockMemoryStores(AsyncAPIResource):
    @cached_property
    def memories(self) -> AsyncBedrockMemories:
        return AsyncBedrockMemories(self._client)

    @cached_property
    def memory_versions(self) -> AsyncBedrockMemoryVersions:
        return AsyncBedrockMemoryVersions(self._client)

    @cached_property
    def with_raw_response(self) -> AsyncBedrockMemoryStoresWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncBedrockMemoryStoresWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncBedrockMemoryStoresWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncBedrockMemoryStoresWithStreamingResponse(self)

    async def create(
        self,
        *,
        name: str,
        backend: Optional[BetaManagedAgentsManagedMemoryStoreBackendParam] | Omit = omit,
        description: str | Omit = omit,
        metadata: Dict[str, str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockMemoryStore:
        """
        Create a Memory Store

        Args:
          name: The name of the memory store, 1 to 255 characters long, without control
              characters. Names don't have to be unique. Shown to the agent in sessions that
              attach the store.

          backend: Where the store's memories are kept. Omitted and null mean
              `{"type": "managed"}`. Can't be changed after create.

          description: Free-text description of what the store contains, up to 1,024 characters. Shown
              to the agent in sessions that attach the store, so word it to be useful to the
              agent.

          metadata: Key-value pairs for your own use. At most 16 pairs, keys up to 64 characters,
              values up to 512 characters.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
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
            "/v1/memory_stores",
            body={
                "name": name,
                "backend": backend,
                "description": description,
                "metadata": metadata,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.memory_stores.create",
                span_route="/v1/memory_stores",
                span_created_id="gen_ai.memory.store.id",
            ),
            cast_to=BetaManagedAgentsBedrockMemoryStore,
        )

    async def retrieve(
        self,
        memory_store_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockMemoryStore:
        """
        Retrieve a Memory Store

        Args:
          memory_store_id: The ID of the memory store to retrieve (`memstore_...`).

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
        return await self._get(
            path_template("/v1/memory_stores/{memory_store_id}", memory_store_id=memory_store_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.memory_stores.retrieve",
                span_route="/v1/memory_stores/{memory_store_id}",
                span_attributes={"gen_ai.memory.store.id": memory_store_id},
            ),
            cast_to=BetaManagedAgentsBedrockMemoryStore,
        )

    async def update(
        self,
        memory_store_id: str,
        *,
        description: Optional[str] | Omit = omit,
        metadata: Optional[Dict[str, Optional[str]]] | Omit = omit,
        name: Optional[str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockMemoryStore:
        """
        Update a Memory Store

        Args:
          memory_store_id: The ID of the memory store to update (`memstore_...`). The request fails with
              HTTP status 400 if the store is archived.

          description: New description for the store, up to 1,024 characters. Pass an empty string to
              clear it.

          metadata: Changes to apply to the memory store's metadata. Keys you leave out keep their
              values.

              Set a key to a string to add or replace it, or to `null` to remove it. After the
              change, the metadata can hold at most 16 key-value pairs. Keys are 1 to 64
              characters long and values at most 512 characters.

          name: The new name of the memory store, 1 to 255 characters long, without control
              characters.

              Sessions created after the change use the new name for the store's directory
              under `/mnt/memory/`.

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
        return await self._post(
            path_template("/v1/memory_stores/{memory_store_id}", memory_store_id=memory_store_id),
            body={
                "description": description,
                "metadata": metadata,
                "name": name,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.memory_stores.update",
                span_route="/v1/memory_stores/{memory_store_id}",
                span_attributes={"gen_ai.memory.store.id": memory_store_id},
            ),
            cast_to=BetaManagedAgentsBedrockMemoryStore,
        )

    def list(
        self,
        *,
        created_at_gte: Union[str, datetime] | Omit = omit,
        created_at_lte: Union[str, datetime] | Omit = omit,
        created_by_me: bool | Omit = omit,
        include_archived: bool | Omit = omit,
        limit: int | Omit = omit,
        page: str | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncPaginator[
        BetaManagedAgentsBedrockMemoryStoreListItem, AsyncPageCursor[BetaManagedAgentsBedrockMemoryStoreListItem]
    ]:
        """
        List Memory Stores

        Args:
          created_at_gte: Return only memory stores created at or after this time (inclusive).

          created_at_lte: Return only memory stores created at or before this time.

          created_by_me: When true, returns only memory stores that the caller created. Default: false.

          include_archived: Include archived stores in results. Defaults to false.

          limit: Maximum number of stores to return per page. Default 20, maximum 100.

          page:
              Opaque pagination cursor from a previous response. It doesn't carry filters:
              resend them with every request.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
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
            "/v1/memory_stores",
            page=AsyncPageCursor[BetaManagedAgentsBedrockMemoryStoreListItem],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "created_at[gte]": created_at_gte,
                    "created_at[lte]": created_at_lte,
                    "created_by_me": created_by_me,
                    "include_archived": include_archived,
                    "limit": limit,
                    "page": page,
                },
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.memory_stores.list",
                span_route="/v1/memory_stores",
            ),
            model=BetaManagedAgentsBedrockMemoryStoreListItem,
        )

    async def delete(
        self,
        memory_store_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsDeletedMemoryStore:
        """
        Delete a Memory Store

        Args:
          memory_store_id: The ID of the memory store to delete (`memstore_...`). Deleting a store can't be
              undone, and no other store can take its ID.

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
        return await self._delete(
            path_template("/v1/memory_stores/{memory_store_id}", memory_store_id=memory_store_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.memory_stores.delete",
                span_route="/v1/memory_stores/{memory_store_id}",
                span_attributes={"gen_ai.memory.store.id": memory_store_id},
            ),
            cast_to=BetaManagedAgentsDeletedMemoryStore,
        )

    async def archive(
        self,
        memory_store_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockMemoryStore:
        """
        Archive a Memory Store

        Args:
          memory_store_id: The ID of the memory store to archive (`memstore_...`). Archiving can't be
              undone. Archiving a store that is already archived returns it unchanged.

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
        return await self._post(
            path_template("/v1/memory_stores/{memory_store_id}/archive", memory_store_id=memory_store_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.memory_stores.archive",
                span_route="/v1/memory_stores/{memory_store_id}/archive",
                span_attributes={"gen_ai.memory.store.id": memory_store_id},
            ),
            cast_to=BetaManagedAgentsBedrockMemoryStore,
        )


class BedrockMemoryStoresWithRawResponse:
    def __init__(self, memory_stores: BedrockMemoryStores) -> None:
        self._memory_stores = memory_stores

        self.create = to_raw_response_wrapper(
            memory_stores.create,
        )
        self.retrieve = to_raw_response_wrapper(
            memory_stores.retrieve,
        )
        self.update = to_raw_response_wrapper(
            memory_stores.update,
        )
        self.list = to_raw_response_wrapper(
            memory_stores.list,
        )
        self.delete = to_raw_response_wrapper(
            memory_stores.delete,
        )
        self.archive = to_raw_response_wrapper(
            memory_stores.archive,
        )

    @cached_property
    def memories(self) -> BedrockMemoriesWithRawResponse:
        return BedrockMemoriesWithRawResponse(self._memory_stores.memories)

    @cached_property
    def memory_versions(self) -> BedrockMemoryVersionsWithRawResponse:
        return BedrockMemoryVersionsWithRawResponse(self._memory_stores.memory_versions)


class AsyncBedrockMemoryStoresWithRawResponse:
    def __init__(self, memory_stores: AsyncBedrockMemoryStores) -> None:
        self._memory_stores = memory_stores

        self.create = async_to_raw_response_wrapper(
            memory_stores.create,
        )
        self.retrieve = async_to_raw_response_wrapper(
            memory_stores.retrieve,
        )
        self.update = async_to_raw_response_wrapper(
            memory_stores.update,
        )
        self.list = async_to_raw_response_wrapper(
            memory_stores.list,
        )
        self.delete = async_to_raw_response_wrapper(
            memory_stores.delete,
        )
        self.archive = async_to_raw_response_wrapper(
            memory_stores.archive,
        )

    @cached_property
    def memories(self) -> AsyncBedrockMemoriesWithRawResponse:
        return AsyncBedrockMemoriesWithRawResponse(self._memory_stores.memories)

    @cached_property
    def memory_versions(self) -> AsyncBedrockMemoryVersionsWithRawResponse:
        return AsyncBedrockMemoryVersionsWithRawResponse(self._memory_stores.memory_versions)


class BedrockMemoryStoresWithStreamingResponse:
    def __init__(self, memory_stores: BedrockMemoryStores) -> None:
        self._memory_stores = memory_stores

        self.create = to_streamed_response_wrapper(
            memory_stores.create,
        )
        self.retrieve = to_streamed_response_wrapper(
            memory_stores.retrieve,
        )
        self.update = to_streamed_response_wrapper(
            memory_stores.update,
        )
        self.list = to_streamed_response_wrapper(
            memory_stores.list,
        )
        self.delete = to_streamed_response_wrapper(
            memory_stores.delete,
        )
        self.archive = to_streamed_response_wrapper(
            memory_stores.archive,
        )

    @cached_property
    def memories(self) -> BedrockMemoriesWithStreamingResponse:
        return BedrockMemoriesWithStreamingResponse(self._memory_stores.memories)

    @cached_property
    def memory_versions(self) -> BedrockMemoryVersionsWithStreamingResponse:
        return BedrockMemoryVersionsWithStreamingResponse(self._memory_stores.memory_versions)


class AsyncBedrockMemoryStoresWithStreamingResponse:
    def __init__(self, memory_stores: AsyncBedrockMemoryStores) -> None:
        self._memory_stores = memory_stores

        self.create = async_to_streamed_response_wrapper(
            memory_stores.create,
        )
        self.retrieve = async_to_streamed_response_wrapper(
            memory_stores.retrieve,
        )
        self.update = async_to_streamed_response_wrapper(
            memory_stores.update,
        )
        self.list = async_to_streamed_response_wrapper(
            memory_stores.list,
        )
        self.delete = async_to_streamed_response_wrapper(
            memory_stores.delete,
        )
        self.archive = async_to_streamed_response_wrapper(
            memory_stores.archive,
        )

    @cached_property
    def memories(self) -> AsyncBedrockMemoriesWithStreamingResponse:
        return AsyncBedrockMemoriesWithStreamingResponse(self._memory_stores.memories)

    @cached_property
    def memory_versions(self) -> AsyncBedrockMemoryVersionsWithStreamingResponse:
        return AsyncBedrockMemoryVersionsWithStreamingResponse(self._memory_stores.memory_versions)
