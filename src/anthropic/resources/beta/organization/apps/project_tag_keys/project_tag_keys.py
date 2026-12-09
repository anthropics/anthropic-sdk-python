from __future__ import annotations

from typing import List, Optional
from itertools import chain

import httpx2

from .values import (
    Values,
    AsyncValues,
    ValuesWithRawResponse,
    AsyncValuesWithRawResponse,
    ValuesWithStreamingResponse,
    AsyncValuesWithStreamingResponse,
)
from ......_types import Body, Omit, Query, Headers, NotGiven, omit, not_given
from ......_utils import is_given, path_template, strip_not_given
from ......_compat import cached_property
from ......_resource import SyncAPIResource, AsyncAPIResource
from ......_response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from ......pagination import SyncPageCursor, AsyncPageCursor
from ......_base_client import AsyncPaginator, make_request_options
from ......types.anthropic_beta_param import AnthropicBetaParam
from ......types.beta.organization.apps.beta_project_tag_key import BetaProjectTagKey

__all__ = ["ProjectTagKeys", "AsyncProjectTagKeys"]


class ProjectTagKeys(SyncAPIResource):
    @cached_property
    def values(self) -> Values:
        return Values(self._client)

    @cached_property
    def with_raw_response(self) -> ProjectTagKeysWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return ProjectTagKeysWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> ProjectTagKeysWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return ProjectTagKeysWithStreamingResponse(self)

    def retrieve(
        self,
        project_tag_key_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaProjectTagKey:
        """
        Retrieve a tag key, archived or not.

        **Accepted credentials:** an organization-level Admin API key with the
        `read:project_tags` scope.

        Every request must include the beta header
        `anthropic-beta: ce-project-tags-2026-10-09`. The SDKs and the `ant` CLI send it
        for you. A request without it, or from an organization that doesn't have access
        to project tags, returns `404`. The Admin API for project tags is in beta for
        eligible Claude Enterprise organizations. See
        [Before you begin](/docs/en/manage-claude/project-tags#before-you-begin).

        Args:
          project_tag_key_id: ID of the tag key (prefixed `tkey_`).

          betas: This endpoint is in beta: requests must send `ce-project-tags-2026-10-09` in
              this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          SandboxEgressRestrictedError:
        """
        if not project_tag_key_id:
            raise ValueError(f"Expected a non-empty value for `project_tag_key_id` but received {project_tag_key_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["ce-project-tags-2026-10-09"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "ce-project-tags-2026-10-09", **(extra_headers or {})}
        return self._get(
            path_template(
                "/v1/organizations/apps/project_tag_keys/{project_tag_key_id}", project_tag_key_id=project_tag_key_id
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.apps.project_tag_keys.retrieve",
                span_route="/v1/organizations/apps/project_tag_keys/{project_tag_key_id}",
                span_attributes={"anthropic.organization.app.project_tag_key.id": project_tag_key_id},
            ),
            cast_to=BetaProjectTagKey,
        )

    def list(
        self,
        *,
        include_archived: bool | Omit = omit,
        limit: int | Omit = omit,
        page: Optional[str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> SyncPageCursor[BetaProjectTagKey]:
        """
        List the organization's tag keys, newest first.

        **Accepted credentials:** an organization-level Admin API key with the
        `read:project_tags` scope.

        Every request must include the beta header
        `anthropic-beta: ce-project-tags-2026-10-09`. The SDKs and the `ant` CLI send it
        for you. A request without it, or from an organization that doesn't have access
        to project tags, returns `404`. The Admin API for project tags is in beta for
        eligible Claude Enterprise organizations. See
        [Before you begin](/docs/en/manage-claude/project-tags#before-you-begin).

        Args:
          include_archived: Whether to include archived tag keys. Defaults to `false`.

          limit: Number of items to return per page.

              Defaults to `20`. Ranges from `1` to `1000`.

          page: Cursor from the previous response's `next_page`. Send it with the same
              `include_archived` as that request. Otherwise, the request returns `400`.

          betas: This endpoint is in beta: requests must send `ce-project-tags-2026-10-09` in
              this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          SandboxEgressRestrictedError:
        """
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["ce-project-tags-2026-10-09"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "ce-project-tags-2026-10-09", **(extra_headers or {})}
        return self._get_api_list(
            "/v1/organizations/apps/project_tag_keys",
            page=SyncPageCursor[BetaProjectTagKey],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "include_archived": include_archived,
                    "limit": limit,
                    "page": page,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.apps.project_tag_keys.list",
                span_route="/v1/organizations/apps/project_tag_keys",
            ),
            model=BetaProjectTagKey,
        )


class AsyncProjectTagKeys(AsyncAPIResource):
    @cached_property
    def values(self) -> AsyncValues:
        return AsyncValues(self._client)

    @cached_property
    def with_raw_response(self) -> AsyncProjectTagKeysWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncProjectTagKeysWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncProjectTagKeysWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncProjectTagKeysWithStreamingResponse(self)

    async def retrieve(
        self,
        project_tag_key_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaProjectTagKey:
        """
        Retrieve a tag key, archived or not.

        **Accepted credentials:** an organization-level Admin API key with the
        `read:project_tags` scope.

        Every request must include the beta header
        `anthropic-beta: ce-project-tags-2026-10-09`. The SDKs and the `ant` CLI send it
        for you. A request without it, or from an organization that doesn't have access
        to project tags, returns `404`. The Admin API for project tags is in beta for
        eligible Claude Enterprise organizations. See
        [Before you begin](/docs/en/manage-claude/project-tags#before-you-begin).

        Args:
          project_tag_key_id: ID of the tag key (prefixed `tkey_`).

          betas: This endpoint is in beta: requests must send `ce-project-tags-2026-10-09` in
              this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          SandboxEgressRestrictedError:
        """
        if not project_tag_key_id:
            raise ValueError(f"Expected a non-empty value for `project_tag_key_id` but received {project_tag_key_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["ce-project-tags-2026-10-09"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "ce-project-tags-2026-10-09", **(extra_headers or {})}
        return await self._get(
            path_template(
                "/v1/organizations/apps/project_tag_keys/{project_tag_key_id}", project_tag_key_id=project_tag_key_id
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.apps.project_tag_keys.retrieve",
                span_route="/v1/organizations/apps/project_tag_keys/{project_tag_key_id}",
                span_attributes={"anthropic.organization.app.project_tag_key.id": project_tag_key_id},
            ),
            cast_to=BetaProjectTagKey,
        )

    def list(
        self,
        *,
        include_archived: bool | Omit = omit,
        limit: int | Omit = omit,
        page: Optional[str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncPaginator[BetaProjectTagKey, AsyncPageCursor[BetaProjectTagKey]]:
        """
        List the organization's tag keys, newest first.

        **Accepted credentials:** an organization-level Admin API key with the
        `read:project_tags` scope.

        Every request must include the beta header
        `anthropic-beta: ce-project-tags-2026-10-09`. The SDKs and the `ant` CLI send it
        for you. A request without it, or from an organization that doesn't have access
        to project tags, returns `404`. The Admin API for project tags is in beta for
        eligible Claude Enterprise organizations. See
        [Before you begin](/docs/en/manage-claude/project-tags#before-you-begin).

        Args:
          include_archived: Whether to include archived tag keys. Defaults to `false`.

          limit: Number of items to return per page.

              Defaults to `20`. Ranges from `1` to `1000`.

          page: Cursor from the previous response's `next_page`. Send it with the same
              `include_archived` as that request. Otherwise, the request returns `400`.

          betas: This endpoint is in beta: requests must send `ce-project-tags-2026-10-09` in
              this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          SandboxEgressRestrictedError:
        """
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["ce-project-tags-2026-10-09"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "ce-project-tags-2026-10-09", **(extra_headers or {})}
        return self._get_api_list(
            "/v1/organizations/apps/project_tag_keys",
            page=AsyncPageCursor[BetaProjectTagKey],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "include_archived": include_archived,
                    "limit": limit,
                    "page": page,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.apps.project_tag_keys.list",
                span_route="/v1/organizations/apps/project_tag_keys",
            ),
            model=BetaProjectTagKey,
        )


class ProjectTagKeysWithRawResponse:
    def __init__(self, project_tag_keys: ProjectTagKeys) -> None:
        self._project_tag_keys = project_tag_keys

        self.retrieve = to_raw_response_wrapper(
            project_tag_keys.retrieve,
        )
        self.list = to_raw_response_wrapper(
            project_tag_keys.list,
        )

    @cached_property
    def values(self) -> ValuesWithRawResponse:
        return ValuesWithRawResponse(self._project_tag_keys.values)


class AsyncProjectTagKeysWithRawResponse:
    def __init__(self, project_tag_keys: AsyncProjectTagKeys) -> None:
        self._project_tag_keys = project_tag_keys

        self.retrieve = async_to_raw_response_wrapper(
            project_tag_keys.retrieve,
        )
        self.list = async_to_raw_response_wrapper(
            project_tag_keys.list,
        )

    @cached_property
    def values(self) -> AsyncValuesWithRawResponse:
        return AsyncValuesWithRawResponse(self._project_tag_keys.values)


class ProjectTagKeysWithStreamingResponse:
    def __init__(self, project_tag_keys: ProjectTagKeys) -> None:
        self._project_tag_keys = project_tag_keys

        self.retrieve = to_streamed_response_wrapper(
            project_tag_keys.retrieve,
        )
        self.list = to_streamed_response_wrapper(
            project_tag_keys.list,
        )

    @cached_property
    def values(self) -> ValuesWithStreamingResponse:
        return ValuesWithStreamingResponse(self._project_tag_keys.values)


class AsyncProjectTagKeysWithStreamingResponse:
    def __init__(self, project_tag_keys: AsyncProjectTagKeys) -> None:
        self._project_tag_keys = project_tag_keys

        self.retrieve = async_to_streamed_response_wrapper(
            project_tag_keys.retrieve,
        )
        self.list = async_to_streamed_response_wrapper(
            project_tag_keys.list,
        )

    @cached_property
    def values(self) -> AsyncValuesWithStreamingResponse:
        return AsyncValuesWithStreamingResponse(self._project_tag_keys.values)
