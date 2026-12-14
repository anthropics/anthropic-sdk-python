from __future__ import annotations

from typing import List, Optional
from typing_extensions import Literal

import httpx2

from ...._types import Body, Omit, Query, Headers, NotGiven, SequenceNotStr, omit, not_given
from ...._utils import path_template
from ...._compat import cached_property
from ...._resource import SyncAPIResource, AsyncAPIResource
from ...._response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from ....pagination import SyncPage, AsyncPage
from ...._base_client import AsyncPaginator, make_request_options
from ....types.beta.organization.beta_api_key import BetaAPIKey
from ....types.beta.organization.beta_api_key_type import BetaAPIKeyType
from ....types.beta.organization.beta_deleted_api_key import BetaDeletedAPIKey

__all__ = ["APIKeys", "AsyncAPIKeys"]


class APIKeys(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> APIKeysWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return APIKeysWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> APIKeysWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return APIKeysWithStreamingResponse(self)

    def retrieve(
        self,
        api_key_id: str,
        *,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaAPIKey:
        """
        Get API Key

        Args:
          api_key_id: ID of the API key.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not api_key_id:
            raise ValueError(f"Expected a non-empty value for `api_key_id` but received {api_key_id!r}")
        return self._get(
            path_template("/v1/organizations/api_keys/{api_key_id}", api_key_id=api_key_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.api_keys.retrieve",
                span_route="/v1/organizations/api_keys/{api_key_id}",
                span_attributes={"anthropic.organization.api_key.id": api_key_id},
            ),
            cast_to=BetaAPIKey,
        )

    def update(
        self,
        api_key_id: str,
        *,
        name: Optional[str] | Omit = omit,
        status: Optional[Literal["active", "archived", "inactive"]] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaAPIKey:
        """
        Update API Key

        Args:
          api_key_id: ID of the API key.

          name: Name of the API key.

          status: Status of the API key.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          OrgAPIKeyLimitExceededError:

          WorkspaceAPIKeyLimitExceededError:

          APIKeyRequesterUnconfirmedError:

          SandboxEgressRestrictedError:
        """
        if not api_key_id:
            raise ValueError(f"Expected a non-empty value for `api_key_id` but received {api_key_id!r}")
        return self._post(
            path_template("/v1/organizations/api_keys/{api_key_id}", api_key_id=api_key_id),
            body={
                "name": name,
                "status": status,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.api_keys.update",
                span_route="/v1/organizations/api_keys/{api_key_id}",
                span_attributes={"anthropic.organization.api_key.id": api_key_id},
            ),
            cast_to=BetaAPIKey,
        )

    def list(
        self,
        *,
        after_id: str | Omit = omit,
        before_id: str | Omit = omit,
        created_by_user_id: Optional[str] | Omit = omit,
        key_types: List[BetaAPIKeyType] | Omit = omit,
        limit: int | Omit = omit,
        principal_ids: SequenceNotStr[str] | Omit = omit,
        status: Optional[Literal["active", "archived", "expired", "inactive"]] | Omit = omit,
        workspace_id: Optional[str] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> SyncPage[BetaAPIKey]:
        """
        List API Keys

        Args:
          after_id: ID of the object to use as a cursor for pagination. When provided, returns the
              page of results immediately after this object.

          before_id: ID of the object to use as a cursor for pagination. When provided, returns the
              page of results immediately before this object.

          created_by_user_id: Filter by the ID of the User who created the object.

          key_types: Filter by type of API key. Admin API keys are listed only if you ask for them.

          limit: Number of items to return per page.

              Defaults to `20`. Ranges from `1` to `1000`.

          principal_ids: Filter by the ID of the user or service account that the API key acts as. An
              empty value matches the API keys that act as neither.

          status: Filter by API key status.

          workspace_id: Filter by Workspace ID.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        return self._get_api_list(
            "/v1/organizations/api_keys",
            page=SyncPage[BetaAPIKey],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "after_id": after_id,
                    "before_id": before_id,
                    "created_by_user_id": created_by_user_id,
                    "key_types": key_types,
                    "limit": limit,
                    "principal_ids": principal_ids,
                    "status": status,
                    "workspace_id": workspace_id,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.api_keys.list",
                span_route="/v1/organizations/api_keys",
            ),
            model=BetaAPIKey,
        )

    def delete(
        self,
        api_key_id: str,
        *,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaDeletedAPIKey:
        """Only an Admin API key can be deleted.

        Archive any other API key instead.

        Requires an API key that acts as a user or service account.

        Args:
          api_key_id: ID of the API key.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          SandboxEgressRestrictedError:
        """
        if not api_key_id:
            raise ValueError(f"Expected a non-empty value for `api_key_id` but received {api_key_id!r}")
        return self._delete(
            path_template("/v1/organizations/api_keys/{api_key_id}", api_key_id=api_key_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.api_keys.delete",
                span_route="/v1/organizations/api_keys/{api_key_id}",
                span_attributes={"anthropic.organization.api_key.id": api_key_id},
            ),
            cast_to=BetaDeletedAPIKey,
        )


class AsyncAPIKeys(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncAPIKeysWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncAPIKeysWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncAPIKeysWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncAPIKeysWithStreamingResponse(self)

    async def retrieve(
        self,
        api_key_id: str,
        *,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaAPIKey:
        """
        Get API Key

        Args:
          api_key_id: ID of the API key.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not api_key_id:
            raise ValueError(f"Expected a non-empty value for `api_key_id` but received {api_key_id!r}")
        return await self._get(
            path_template("/v1/organizations/api_keys/{api_key_id}", api_key_id=api_key_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.api_keys.retrieve",
                span_route="/v1/organizations/api_keys/{api_key_id}",
                span_attributes={"anthropic.organization.api_key.id": api_key_id},
            ),
            cast_to=BetaAPIKey,
        )

    async def update(
        self,
        api_key_id: str,
        *,
        name: Optional[str] | Omit = omit,
        status: Optional[Literal["active", "archived", "inactive"]] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaAPIKey:
        """
        Update API Key

        Args:
          api_key_id: ID of the API key.

          name: Name of the API key.

          status: Status of the API key.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          OrgAPIKeyLimitExceededError:

          WorkspaceAPIKeyLimitExceededError:

          APIKeyRequesterUnconfirmedError:

          SandboxEgressRestrictedError:
        """
        if not api_key_id:
            raise ValueError(f"Expected a non-empty value for `api_key_id` but received {api_key_id!r}")
        return await self._post(
            path_template("/v1/organizations/api_keys/{api_key_id}", api_key_id=api_key_id),
            body={
                "name": name,
                "status": status,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.api_keys.update",
                span_route="/v1/organizations/api_keys/{api_key_id}",
                span_attributes={"anthropic.organization.api_key.id": api_key_id},
            ),
            cast_to=BetaAPIKey,
        )

    def list(
        self,
        *,
        after_id: str | Omit = omit,
        before_id: str | Omit = omit,
        created_by_user_id: Optional[str] | Omit = omit,
        key_types: List[BetaAPIKeyType] | Omit = omit,
        limit: int | Omit = omit,
        principal_ids: SequenceNotStr[str] | Omit = omit,
        status: Optional[Literal["active", "archived", "expired", "inactive"]] | Omit = omit,
        workspace_id: Optional[str] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncPaginator[BetaAPIKey, AsyncPage[BetaAPIKey]]:
        """
        List API Keys

        Args:
          after_id: ID of the object to use as a cursor for pagination. When provided, returns the
              page of results immediately after this object.

          before_id: ID of the object to use as a cursor for pagination. When provided, returns the
              page of results immediately before this object.

          created_by_user_id: Filter by the ID of the User who created the object.

          key_types: Filter by type of API key. Admin API keys are listed only if you ask for them.

          limit: Number of items to return per page.

              Defaults to `20`. Ranges from `1` to `1000`.

          principal_ids: Filter by the ID of the user or service account that the API key acts as. An
              empty value matches the API keys that act as neither.

          status: Filter by API key status.

          workspace_id: Filter by Workspace ID.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        return self._get_api_list(
            "/v1/organizations/api_keys",
            page=AsyncPage[BetaAPIKey],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "after_id": after_id,
                    "before_id": before_id,
                    "created_by_user_id": created_by_user_id,
                    "key_types": key_types,
                    "limit": limit,
                    "principal_ids": principal_ids,
                    "status": status,
                    "workspace_id": workspace_id,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.api_keys.list",
                span_route="/v1/organizations/api_keys",
            ),
            model=BetaAPIKey,
        )

    async def delete(
        self,
        api_key_id: str,
        *,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaDeletedAPIKey:
        """Only an Admin API key can be deleted.

        Archive any other API key instead.

        Requires an API key that acts as a user or service account.

        Args:
          api_key_id: ID of the API key.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          SandboxEgressRestrictedError:
        """
        if not api_key_id:
            raise ValueError(f"Expected a non-empty value for `api_key_id` but received {api_key_id!r}")
        return await self._delete(
            path_template("/v1/organizations/api_keys/{api_key_id}", api_key_id=api_key_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.api_keys.delete",
                span_route="/v1/organizations/api_keys/{api_key_id}",
                span_attributes={"anthropic.organization.api_key.id": api_key_id},
            ),
            cast_to=BetaDeletedAPIKey,
        )


class APIKeysWithRawResponse:
    def __init__(self, api_keys: APIKeys) -> None:
        self._api_keys = api_keys

        self.retrieve = to_raw_response_wrapper(
            api_keys.retrieve,
        )
        self.update = to_raw_response_wrapper(
            api_keys.update,
        )
        self.list = to_raw_response_wrapper(
            api_keys.list,
        )
        self.delete = to_raw_response_wrapper(
            api_keys.delete,
        )


class AsyncAPIKeysWithRawResponse:
    def __init__(self, api_keys: AsyncAPIKeys) -> None:
        self._api_keys = api_keys

        self.retrieve = async_to_raw_response_wrapper(
            api_keys.retrieve,
        )
        self.update = async_to_raw_response_wrapper(
            api_keys.update,
        )
        self.list = async_to_raw_response_wrapper(
            api_keys.list,
        )
        self.delete = async_to_raw_response_wrapper(
            api_keys.delete,
        )


class APIKeysWithStreamingResponse:
    def __init__(self, api_keys: APIKeys) -> None:
        self._api_keys = api_keys

        self.retrieve = to_streamed_response_wrapper(
            api_keys.retrieve,
        )
        self.update = to_streamed_response_wrapper(
            api_keys.update,
        )
        self.list = to_streamed_response_wrapper(
            api_keys.list,
        )
        self.delete = to_streamed_response_wrapper(
            api_keys.delete,
        )


class AsyncAPIKeysWithStreamingResponse:
    def __init__(self, api_keys: AsyncAPIKeys) -> None:
        self._api_keys = api_keys

        self.retrieve = async_to_streamed_response_wrapper(
            api_keys.retrieve,
        )
        self.update = async_to_streamed_response_wrapper(
            api_keys.update,
        )
        self.list = async_to_streamed_response_wrapper(
            api_keys.list,
        )
        self.delete = async_to_streamed_response_wrapper(
            api_keys.delete,
        )
