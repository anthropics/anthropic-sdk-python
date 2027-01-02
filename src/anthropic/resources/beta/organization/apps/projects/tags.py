from __future__ import annotations

from typing import Dict, List, Optional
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
from ......_base_client import make_request_options
from ......types.anthropic_beta_param import AnthropicBetaParam
from ......types.beta.organization.apps.projects.beta_project_tags import BetaProjectTags

__all__ = ["Tags", "AsyncTags"]


class Tags(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> TagsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return TagsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> TagsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return TagsWithStreamingResponse(self)

    def retrieve(
        self,
        claude_project_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaProjectTags:
        """Retrieve a project's tags.

        Not every project can have tags.

        See
        [Which projects can have tags](/docs/en/manage-claude/project-tags#which-projects-can-have-tags).

        **Accepted credentials:** an organization-level Admin API key with the
        `read:project_tags` scope.

        Every request must include the beta header
        `anthropic-beta: ce-project-tags-2026-10-09`. The SDKs and the `ant` CLI send it
        for you. A request without it, or from an organization that doesn't have access
        to project tags, returns `404`. The Admin API for project tags is in beta for
        eligible Claude Enterprise organizations. See
        [Before you begin](/docs/en/manage-claude/project-tags#before-you-begin).

        Args:
          claude_project_id: ID of the project. Treat it as an opaque string. These endpoints don't list
              projects. To get the ID, see
              [Find a project's ID](/docs/en/manage-claude/project-tags#find-a-projects-id).

          betas: This endpoint is in beta: requests must send `ce-project-tags-2026-10-09` in
              this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          SandboxEgressRestrictedError:
        """
        if not claude_project_id:
            raise ValueError(f"Expected a non-empty value for `claude_project_id` but received {claude_project_id!r}")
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
                "/v1/organizations/apps/projects/{claude_project_id}/tags", claude_project_id=claude_project_id
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.apps.projects.tags.retrieve",
                span_route="/v1/organizations/apps/projects/{claude_project_id}/tags",
                span_attributes={"anthropic.organization.app.project.id": claude_project_id},
            ),
            cast_to=BetaProjectTags,
        )

    def update(
        self,
        claude_project_id: str,
        *,
        tags: Dict[str, Optional[str]],
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaProjectTags:
        """Set or remove a project's tags, merging the changes into the tags it has.

        Values
        for keys you don't name are kept.

        Not every project can have tags. See
        [Which projects can have tags](/docs/en/manage-claude/project-tags#which-projects-can-have-tags).

        A tag set with an upgraded project's classic ID stays on the classic project and
        doesn't reach the upgraded project.

        On the project that the request names, all of the changes apply, or none do. A
        project can have values for at most 16 tag keys, archived keys included. The
        limit applies to the result, so one request can remove a tag and add another.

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
          claude_project_id: ID of the project. Treat it as an opaque string. These endpoints don't list
              projects. To get the ID, see
              [Find a project's ID](/docs/en/manage-claude/project-tags#find-a-projects-id).

          tags: Changes to merge into the project's tags, at most 64 tag keys. Each name must
              match a tag key's `key` exactly, including letter case. A string of 1 to 256
              characters sets or replaces the tag key's value, and `null` removes it. Tag keys
              that you don't name keep their values, and `{}` changes nothing.

          betas: This endpoint is in beta: requests must send `ce-project-tags-2026-10-09` in
              this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaInvalidTagValueError:

          BetaTagKeyArchivedError:

          BetaTagValueArchivedError:

          BetaTagValueNotOnListError:

          BetaTooManyUnlistedTagValuesError:

          BetaUnknownTagKeyError:

          SandboxEgressRestrictedError:
        """
        if not claude_project_id:
            raise ValueError(f"Expected a non-empty value for `claude_project_id` but received {claude_project_id!r}")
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
                "/v1/organizations/apps/projects/{claude_project_id}/tags", claude_project_id=claude_project_id
            ),
            body={"tags": tags},
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.apps.projects.tags.update",
                span_route="/v1/organizations/apps/projects/{claude_project_id}/tags",
                span_attributes={"anthropic.organization.app.project.id": claude_project_id},
            ),
            cast_to=BetaProjectTags,
        )


class AsyncTags(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncTagsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncTagsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncTagsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncTagsWithStreamingResponse(self)

    async def retrieve(
        self,
        claude_project_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaProjectTags:
        """Retrieve a project's tags.

        Not every project can have tags.

        See
        [Which projects can have tags](/docs/en/manage-claude/project-tags#which-projects-can-have-tags).

        **Accepted credentials:** an organization-level Admin API key with the
        `read:project_tags` scope.

        Every request must include the beta header
        `anthropic-beta: ce-project-tags-2026-10-09`. The SDKs and the `ant` CLI send it
        for you. A request without it, or from an organization that doesn't have access
        to project tags, returns `404`. The Admin API for project tags is in beta for
        eligible Claude Enterprise organizations. See
        [Before you begin](/docs/en/manage-claude/project-tags#before-you-begin).

        Args:
          claude_project_id: ID of the project. Treat it as an opaque string. These endpoints don't list
              projects. To get the ID, see
              [Find a project's ID](/docs/en/manage-claude/project-tags#find-a-projects-id).

          betas: This endpoint is in beta: requests must send `ce-project-tags-2026-10-09` in
              this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          SandboxEgressRestrictedError:
        """
        if not claude_project_id:
            raise ValueError(f"Expected a non-empty value for `claude_project_id` but received {claude_project_id!r}")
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
                "/v1/organizations/apps/projects/{claude_project_id}/tags", claude_project_id=claude_project_id
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.apps.projects.tags.retrieve",
                span_route="/v1/organizations/apps/projects/{claude_project_id}/tags",
                span_attributes={"anthropic.organization.app.project.id": claude_project_id},
            ),
            cast_to=BetaProjectTags,
        )

    async def update(
        self,
        claude_project_id: str,
        *,
        tags: Dict[str, Optional[str]],
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaProjectTags:
        """Set or remove a project's tags, merging the changes into the tags it has.

        Values
        for keys you don't name are kept.

        Not every project can have tags. See
        [Which projects can have tags](/docs/en/manage-claude/project-tags#which-projects-can-have-tags).

        A tag set with an upgraded project's classic ID stays on the classic project and
        doesn't reach the upgraded project.

        On the project that the request names, all of the changes apply, or none do. A
        project can have values for at most 16 tag keys, archived keys included. The
        limit applies to the result, so one request can remove a tag and add another.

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
          claude_project_id: ID of the project. Treat it as an opaque string. These endpoints don't list
              projects. To get the ID, see
              [Find a project's ID](/docs/en/manage-claude/project-tags#find-a-projects-id).

          tags: Changes to merge into the project's tags, at most 64 tag keys. Each name must
              match a tag key's `key` exactly, including letter case. A string of 1 to 256
              characters sets or replaces the tag key's value, and `null` removes it. Tag keys
              that you don't name keep their values, and `{}` changes nothing.

          betas: This endpoint is in beta: requests must send `ce-project-tags-2026-10-09` in
              this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaInvalidTagValueError:

          BetaTagKeyArchivedError:

          BetaTagValueArchivedError:

          BetaTagValueNotOnListError:

          BetaTooManyUnlistedTagValuesError:

          BetaUnknownTagKeyError:

          SandboxEgressRestrictedError:
        """
        if not claude_project_id:
            raise ValueError(f"Expected a non-empty value for `claude_project_id` but received {claude_project_id!r}")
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
                "/v1/organizations/apps/projects/{claude_project_id}/tags", claude_project_id=claude_project_id
            ),
            body={"tags": tags},
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.apps.projects.tags.update",
                span_route="/v1/organizations/apps/projects/{claude_project_id}/tags",
                span_attributes={"anthropic.organization.app.project.id": claude_project_id},
            ),
            cast_to=BetaProjectTags,
        )


class TagsWithRawResponse:
    def __init__(self, tags: Tags) -> None:
        self._tags = tags

        self.retrieve = to_raw_response_wrapper(
            tags.retrieve,
        )
        self.update = to_raw_response_wrapper(
            tags.update,
        )


class AsyncTagsWithRawResponse:
    def __init__(self, tags: AsyncTags) -> None:
        self._tags = tags

        self.retrieve = async_to_raw_response_wrapper(
            tags.retrieve,
        )
        self.update = async_to_raw_response_wrapper(
            tags.update,
        )


class TagsWithStreamingResponse:
    def __init__(self, tags: Tags) -> None:
        self._tags = tags

        self.retrieve = to_streamed_response_wrapper(
            tags.retrieve,
        )
        self.update = to_streamed_response_wrapper(
            tags.update,
        )


class AsyncTagsWithStreamingResponse:
    def __init__(self, tags: AsyncTags) -> None:
        self._tags = tags

        self.retrieve = async_to_streamed_response_wrapper(
            tags.retrieve,
        )
        self.update = async_to_streamed_response_wrapper(
            tags.update,
        )
