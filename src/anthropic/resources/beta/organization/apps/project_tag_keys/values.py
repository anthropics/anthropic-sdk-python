from __future__ import annotations

from typing import List, Optional
from itertools import chain

import httpx2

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
from ......types.beta.organization.apps.project_tag_keys.beta_project_tag_value import BetaProjectTagValue

__all__ = ["Values", "AsyncValues"]


class Values(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> ValuesWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return ValuesWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> ValuesWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return ValuesWithStreamingResponse(self)

    def create(
        self,
        project_tag_key_id: str,
        *,
        value: str,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaProjectTagValue:
        """Add a value to a tag key's list.

        A value that's already on the list is returned
        unchanged. If it's archived, it stays archived, so check `archived_at` in the
        response.

        If the key's `allow_any_value` is `true`, the request returns a `400` with error
        code `tag_key_not_list`. If the key is archived, it returns a `400` with error
        code `tag_key_archived`.

        **Accepted credentials:** an organization-level Admin API key with the
        `write:project_tags` scope.

        Every request must include the beta header
        `anthropic-beta: ce-project-tags-2026-10-09`. The SDKs and the `ant` CLI send it
        for you. A request without it, or from an organization that doesn't have access
        to project tags, returns `404`. The Admin API for project tags is in beta for
        eligible Claude Enterprise organizations. See
        [Before you begin](/docs/en/manage-claude/project-tags#before-you-begin).

        A write that returns `503` may have applied. Retrying it is safe.

        Args:
          project_tag_key_id: ID of the tag key (prefixed `tkey_`).

          value: The value to add, 1 to 256 characters. A value that's already on the list,
              compared exactly and case-sensitively, is returned unchanged. If it's archived,
              it stays archived, so check `archived_at` in the response.

          betas: This endpoint is in beta: requests must send `ce-project-tags-2026-10-09` in
              this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaInvalidTagValueError:

          BetaTagKeyArchivedError:

          BetaTagKeyNotListError:

          BetaTooManyListedTagValuesError:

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
        return self._post(
            path_template(
                "/v1/organizations/apps/project_tag_keys/{project_tag_key_id}/values",
                project_tag_key_id=project_tag_key_id,
            ),
            body={"value": value},
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.apps.project_tag_keys.values.create",
                span_route="/v1/organizations/apps/project_tag_keys/{project_tag_key_id}/values",
                span_attributes={"anthropic.organization.app.project_tag_key.id": project_tag_key_id},
            ),
            cast_to=BetaProjectTagValue,
        )

    def list(
        self,
        project_tag_key_id: str,
        *,
        include_archived: bool | Omit = omit,
        limit: int | Omit = omit,
        page: Optional[str] | Omit = omit,
        prefix: Optional[str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> SyncPageCursor[BetaProjectTagValue]:
        """
        List the values on a tag key's list, ordered by their lower-case form.

        If the key's `allow_any_value` is `true`, the request returns a `400` with error
        code `tag_key_not_list`, even if the key still has a list from before it was
        switched to allow any value.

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

          include_archived: Whether to include archived values. Defaults to `false`.

          limit: Number of items to return per page.

              Defaults to `20`. Ranges from `1` to `100`.

          page: Cursor from the previous response's `next_page`. Send it with the same
              `include_archived` and `prefix` as that request. Otherwise, the request returns
              `400`.

          prefix: Only return values that begin with this text, ignoring letter case. Must be 1 to
              256 characters.

          betas: This endpoint is in beta: requests must send `ce-project-tags-2026-10-09` in
              this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaTagKeyNotListError:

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
        return self._get_api_list(
            path_template(
                "/v1/organizations/apps/project_tag_keys/{project_tag_key_id}/values",
                project_tag_key_id=project_tag_key_id,
            ),
            page=SyncPageCursor[BetaProjectTagValue],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "include_archived": include_archived,
                    "limit": limit,
                    "page": page,
                    "prefix": prefix,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.apps.project_tag_keys.values.list",
                span_route="/v1/organizations/apps/project_tag_keys/{project_tag_key_id}/values",
                span_attributes={"anthropic.organization.app.project_tag_key.id": project_tag_key_id},
            ),
            model=BetaProjectTagValue,
        )


class AsyncValues(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncValuesWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncValuesWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncValuesWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncValuesWithStreamingResponse(self)

    async def create(
        self,
        project_tag_key_id: str,
        *,
        value: str,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaProjectTagValue:
        """Add a value to a tag key's list.

        A value that's already on the list is returned
        unchanged. If it's archived, it stays archived, so check `archived_at` in the
        response.

        If the key's `allow_any_value` is `true`, the request returns a `400` with error
        code `tag_key_not_list`. If the key is archived, it returns a `400` with error
        code `tag_key_archived`.

        **Accepted credentials:** an organization-level Admin API key with the
        `write:project_tags` scope.

        Every request must include the beta header
        `anthropic-beta: ce-project-tags-2026-10-09`. The SDKs and the `ant` CLI send it
        for you. A request without it, or from an organization that doesn't have access
        to project tags, returns `404`. The Admin API for project tags is in beta for
        eligible Claude Enterprise organizations. See
        [Before you begin](/docs/en/manage-claude/project-tags#before-you-begin).

        A write that returns `503` may have applied. Retrying it is safe.

        Args:
          project_tag_key_id: ID of the tag key (prefixed `tkey_`).

          value: The value to add, 1 to 256 characters. A value that's already on the list,
              compared exactly and case-sensitively, is returned unchanged. If it's archived,
              it stays archived, so check `archived_at` in the response.

          betas: This endpoint is in beta: requests must send `ce-project-tags-2026-10-09` in
              this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaInvalidTagValueError:

          BetaTagKeyArchivedError:

          BetaTagKeyNotListError:

          BetaTooManyListedTagValuesError:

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
        return await self._post(
            path_template(
                "/v1/organizations/apps/project_tag_keys/{project_tag_key_id}/values",
                project_tag_key_id=project_tag_key_id,
            ),
            body={"value": value},
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.apps.project_tag_keys.values.create",
                span_route="/v1/organizations/apps/project_tag_keys/{project_tag_key_id}/values",
                span_attributes={"anthropic.organization.app.project_tag_key.id": project_tag_key_id},
            ),
            cast_to=BetaProjectTagValue,
        )

    def list(
        self,
        project_tag_key_id: str,
        *,
        include_archived: bool | Omit = omit,
        limit: int | Omit = omit,
        page: Optional[str] | Omit = omit,
        prefix: Optional[str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncPaginator[BetaProjectTagValue, AsyncPageCursor[BetaProjectTagValue]]:
        """
        List the values on a tag key's list, ordered by their lower-case form.

        If the key's `allow_any_value` is `true`, the request returns a `400` with error
        code `tag_key_not_list`, even if the key still has a list from before it was
        switched to allow any value.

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

          include_archived: Whether to include archived values. Defaults to `false`.

          limit: Number of items to return per page.

              Defaults to `20`. Ranges from `1` to `100`.

          page: Cursor from the previous response's `next_page`. Send it with the same
              `include_archived` and `prefix` as that request. Otherwise, the request returns
              `400`.

          prefix: Only return values that begin with this text, ignoring letter case. Must be 1 to
              256 characters.

          betas: This endpoint is in beta: requests must send `ce-project-tags-2026-10-09` in
              this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaTagKeyNotListError:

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
        return self._get_api_list(
            path_template(
                "/v1/organizations/apps/project_tag_keys/{project_tag_key_id}/values",
                project_tag_key_id=project_tag_key_id,
            ),
            page=AsyncPageCursor[BetaProjectTagValue],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "include_archived": include_archived,
                    "limit": limit,
                    "page": page,
                    "prefix": prefix,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.apps.project_tag_keys.values.list",
                span_route="/v1/organizations/apps/project_tag_keys/{project_tag_key_id}/values",
                span_attributes={"anthropic.organization.app.project_tag_key.id": project_tag_key_id},
            ),
            model=BetaProjectTagValue,
        )


class ValuesWithRawResponse:
    def __init__(self, values: Values) -> None:
        self._values = values

        self.create = to_raw_response_wrapper(
            values.create,
        )
        self.list = to_raw_response_wrapper(
            values.list,
        )


class AsyncValuesWithRawResponse:
    def __init__(self, values: AsyncValues) -> None:
        self._values = values

        self.create = async_to_raw_response_wrapper(
            values.create,
        )
        self.list = async_to_raw_response_wrapper(
            values.list,
        )


class ValuesWithStreamingResponse:
    def __init__(self, values: Values) -> None:
        self._values = values

        self.create = to_streamed_response_wrapper(
            values.create,
        )
        self.list = to_streamed_response_wrapper(
            values.list,
        )


class AsyncValuesWithStreamingResponse:
    def __init__(self, values: AsyncValues) -> None:
        self._values = values

        self.create = async_to_streamed_response_wrapper(
            values.create,
        )
        self.list = async_to_streamed_response_wrapper(
            values.list,
        )
