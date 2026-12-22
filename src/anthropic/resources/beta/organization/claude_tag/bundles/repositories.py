from __future__ import annotations

from typing import List, Optional
from itertools import chain

import httpx2

from ......_types import Body, Omit, Query, Headers, NotGiven, SequenceNotStr, omit, not_given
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
from ......types.beta.organization.claude_tag.bundles.beta_claude_tag_bundle_repositories import (
    BetaClaudeTagBundleRepositories,
)

__all__ = ["Repositories", "AsyncRepositories"]


class Repositories(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> RepositoriesWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return RepositoriesWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> RepositoriesWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return RepositoriesWithStreamingResponse(self)

    def retrieve(
        self,
        bundle_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundleRepositories:
        """
        Get the GitHub repositories a Bundle grants Claude write access or read-only
        access to, by their current names. Access to a personal account's repositories
        and access that Claude's GitHub App cannot use now are not returned.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          betas: This endpoint is in beta: requests must send
              `experimental-claude-tag-2026-10-21` in this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaAPIKeyScopeMissingError:

          BetaClaudeTagWritesNotEnabledError:

          BetaComplianceConfigurationRestrictedError:

          BetaOrganizationLevelScopedAPIKeyRequiredError:
        """
        if not bundle_id:
            raise ValueError(f"Expected a non-empty value for `bundle_id` but received {bundle_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["experimental-claude-tag-2026-10-21"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "experimental-claude-tag-2026-10-21", **(extra_headers or {})}
        return self._get(
            path_template("/v1/organizations/claude_tag/bundles/{bundle_id}/repositories", bundle_id=bundle_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.repositories.retrieve",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/repositories",
                span_attributes={"anthropic.organization.claude_tag.bundle.id": bundle_id},
            ),
            cast_to=BetaClaudeTagBundleRepositories,
        )

    def update(
        self,
        bundle_id: str,
        *,
        read_only_repositories: Optional[SequenceNotStr[str]] | Omit = omit,
        repositories: Optional[SequenceNotStr[str]] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundleRepositories:
        """
        Replace the GitHub repositories a Bundle grants Claude write access or read-only
        access to. A list left out is unchanged, and null or an empty list clears it. To
        move a repository from one list to the other, send both lists. An entry the list
        does not hold must be available to the organization. Access that a read does not
        return is left as it is, except that adding `owner/*` removes access to a
        repository that Claude's GitHub App no longer reaches in that GitHub
        organization. The later of two updates wins. Some Bundles are managed in
        claude.ai, and an update of one returns 400.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          read_only_repositories: The whole list of repositories with read-only access. Each entry the update adds
              has the form `owner/repo`. Order and letter case are ignored. At most 1,000
              distinct entries when the update adds one. Null or an empty list clears it.

          repositories: The whole list, in the forms a read returns. Order and letter case are ignored.
              At most 1,000 distinct entries when the update adds one. Null or an empty list
              clears it.

          betas: This endpoint is in beta: requests must send
              `experimental-claude-tag-2026-10-21` in this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaBundleAttachmentNotSupportedError:

          BetaBundleOnCallError:

          BetaCMEKNotRuledOutError:

          BetaCMEKOperationUnsupportedError:

          BetaRepositoryLimitExceededError:

          BetaRepositoryNotAvailableError:

          BetaRepositoryReadOnlyError:

          BetaRepositoryRenamedError:

          BetaRepositoryWritableError:

          BetaAPIKeyScopeMissingError:

          BetaClaudeTagWritesNotEnabledError:

          BetaComplianceConfigurationRestrictedError:

          BetaOrganizationLevelScopedAPIKeyRequiredError:

          BetaRemoteSessionsNotEnabledError:

          BetaSlackChannelSetUpSettingsConflictError:
        """
        if not bundle_id:
            raise ValueError(f"Expected a non-empty value for `bundle_id` but received {bundle_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["experimental-claude-tag-2026-10-21"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "experimental-claude-tag-2026-10-21", **(extra_headers or {})}
        return self._post(
            path_template("/v1/organizations/claude_tag/bundles/{bundle_id}/repositories", bundle_id=bundle_id),
            body={
                "read_only_repositories": read_only_repositories,
                "repositories": repositories,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.repositories.update",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/repositories",
                span_attributes={"anthropic.organization.claude_tag.bundle.id": bundle_id},
            ),
            cast_to=BetaClaudeTagBundleRepositories,
        )


class AsyncRepositories(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncRepositoriesWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncRepositoriesWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncRepositoriesWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncRepositoriesWithStreamingResponse(self)

    async def retrieve(
        self,
        bundle_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundleRepositories:
        """
        Get the GitHub repositories a Bundle grants Claude write access or read-only
        access to, by their current names. Access to a personal account's repositories
        and access that Claude's GitHub App cannot use now are not returned.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          betas: This endpoint is in beta: requests must send
              `experimental-claude-tag-2026-10-21` in this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaAPIKeyScopeMissingError:

          BetaClaudeTagWritesNotEnabledError:

          BetaComplianceConfigurationRestrictedError:

          BetaOrganizationLevelScopedAPIKeyRequiredError:
        """
        if not bundle_id:
            raise ValueError(f"Expected a non-empty value for `bundle_id` but received {bundle_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["experimental-claude-tag-2026-10-21"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "experimental-claude-tag-2026-10-21", **(extra_headers or {})}
        return await self._get(
            path_template("/v1/organizations/claude_tag/bundles/{bundle_id}/repositories", bundle_id=bundle_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.repositories.retrieve",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/repositories",
                span_attributes={"anthropic.organization.claude_tag.bundle.id": bundle_id},
            ),
            cast_to=BetaClaudeTagBundleRepositories,
        )

    async def update(
        self,
        bundle_id: str,
        *,
        read_only_repositories: Optional[SequenceNotStr[str]] | Omit = omit,
        repositories: Optional[SequenceNotStr[str]] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundleRepositories:
        """
        Replace the GitHub repositories a Bundle grants Claude write access or read-only
        access to. A list left out is unchanged, and null or an empty list clears it. To
        move a repository from one list to the other, send both lists. An entry the list
        does not hold must be available to the organization. Access that a read does not
        return is left as it is, except that adding `owner/*` removes access to a
        repository that Claude's GitHub App no longer reaches in that GitHub
        organization. The later of two updates wins. Some Bundles are managed in
        claude.ai, and an update of one returns 400.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          read_only_repositories: The whole list of repositories with read-only access. Each entry the update adds
              has the form `owner/repo`. Order and letter case are ignored. At most 1,000
              distinct entries when the update adds one. Null or an empty list clears it.

          repositories: The whole list, in the forms a read returns. Order and letter case are ignored.
              At most 1,000 distinct entries when the update adds one. Null or an empty list
              clears it.

          betas: This endpoint is in beta: requests must send
              `experimental-claude-tag-2026-10-21` in this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaBundleAttachmentNotSupportedError:

          BetaBundleOnCallError:

          BetaCMEKNotRuledOutError:

          BetaCMEKOperationUnsupportedError:

          BetaRepositoryLimitExceededError:

          BetaRepositoryNotAvailableError:

          BetaRepositoryReadOnlyError:

          BetaRepositoryRenamedError:

          BetaRepositoryWritableError:

          BetaAPIKeyScopeMissingError:

          BetaClaudeTagWritesNotEnabledError:

          BetaComplianceConfigurationRestrictedError:

          BetaOrganizationLevelScopedAPIKeyRequiredError:

          BetaRemoteSessionsNotEnabledError:

          BetaSlackChannelSetUpSettingsConflictError:
        """
        if not bundle_id:
            raise ValueError(f"Expected a non-empty value for `bundle_id` but received {bundle_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["experimental-claude-tag-2026-10-21"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "experimental-claude-tag-2026-10-21", **(extra_headers or {})}
        return await self._post(
            path_template("/v1/organizations/claude_tag/bundles/{bundle_id}/repositories", bundle_id=bundle_id),
            body={
                "read_only_repositories": read_only_repositories,
                "repositories": repositories,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.repositories.update",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/repositories",
                span_attributes={"anthropic.organization.claude_tag.bundle.id": bundle_id},
            ),
            cast_to=BetaClaudeTagBundleRepositories,
        )


class RepositoriesWithRawResponse:
    def __init__(self, repositories: Repositories) -> None:
        self._repositories = repositories

        self.retrieve = to_raw_response_wrapper(
            repositories.retrieve,
        )
        self.update = to_raw_response_wrapper(
            repositories.update,
        )


class AsyncRepositoriesWithRawResponse:
    def __init__(self, repositories: AsyncRepositories) -> None:
        self._repositories = repositories

        self.retrieve = async_to_raw_response_wrapper(
            repositories.retrieve,
        )
        self.update = async_to_raw_response_wrapper(
            repositories.update,
        )


class RepositoriesWithStreamingResponse:
    def __init__(self, repositories: Repositories) -> None:
        self._repositories = repositories

        self.retrieve = to_streamed_response_wrapper(
            repositories.retrieve,
        )
        self.update = to_streamed_response_wrapper(
            repositories.update,
        )


class AsyncRepositoriesWithStreamingResponse:
    def __init__(self, repositories: AsyncRepositories) -> None:
        self._repositories = repositories

        self.retrieve = async_to_streamed_response_wrapper(
            repositories.retrieve,
        )
        self.update = async_to_streamed_response_wrapper(
            repositories.update,
        )
