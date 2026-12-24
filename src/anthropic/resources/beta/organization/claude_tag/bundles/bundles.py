from __future__ import annotations

from typing import List, Optional
from itertools import chain

import httpx2

from .domains import (
    Domains,
    AsyncDomains,
    DomainsWithRawResponse,
    AsyncDomainsWithRawResponse,
    DomainsWithStreamingResponse,
    AsyncDomainsWithStreamingResponse,
)
from .plugins import (
    Plugins,
    AsyncPlugins,
    PluginsWithRawResponse,
    AsyncPluginsWithRawResponse,
    PluginsWithStreamingResponse,
    AsyncPluginsWithStreamingResponse,
)
from .targets import (
    Targets,
    AsyncTargets,
    TargetsWithRawResponse,
    AsyncTargetsWithRawResponse,
    TargetsWithStreamingResponse,
    AsyncTargetsWithStreamingResponse,
)
from ......_types import Body, Omit, Query, Headers, NotGiven, omit, not_given
from ......_utils import is_given, path_template, strip_not_given
from .credentials import (
    Credentials,
    AsyncCredentials,
    CredentialsWithRawResponse,
    AsyncCredentialsWithRawResponse,
    CredentialsWithStreamingResponse,
    AsyncCredentialsWithStreamingResponse,
)
from ......_compat import cached_property
from .repositories import (
    Repositories,
    AsyncRepositories,
    RepositoriesWithRawResponse,
    AsyncRepositoriesWithRawResponse,
    RepositoriesWithStreamingResponse,
    AsyncRepositoriesWithStreamingResponse,
)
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
from ......types.beta.organization.claude_tag.beta_claude_tag_bundle import BetaClaudeTagBundle

__all__ = ["Bundles", "AsyncBundles"]


class Bundles(SyncAPIResource):
    @cached_property
    def plugins(self) -> Plugins:
        return Plugins(self._client)

    @cached_property
    def repositories(self) -> Repositories:
        return Repositories(self._client)

    @cached_property
    def credentials(self) -> Credentials:
        return Credentials(self._client)

    @cached_property
    def domains(self) -> Domains:
        return Domains(self._client)

    @cached_property
    def targets(self) -> Targets:
        return Targets(self._client)

    @cached_property
    def with_raw_response(self) -> BundlesWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return BundlesWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> BundlesWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return BundlesWithStreamingResponse(self)

    def create(
        self,
        *,
        display_name: str,
        description: Optional[str] | Omit = omit,
        instructions: Optional[str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundle:
        """Create a Bundle.

        The new Bundle grants nothing and is not attached to anything.
        Two Bundles can have the same `display_name`, so sending the request again
        creates a second Bundle. After a timeout or a 5xx error, wait briefly, then list
        the Bundles before you send the request again. The request returns 400 if the
        organization already has 400 or more Bundles.

        Args:
          display_name: The Bundle's name: a single line of up to 200 bytes (UTF-8) that is not blank.
              Another Bundle can have the same name.

          description: What the Bundle is for, up to 2,000 bytes (UTF-8). Leading and trailing white
              space is removed. If null or blank, the Bundle has no description.

          instructions: Instructions for Claude, up to 10,000 bytes (UTF-8), added to the instructions
              of every session that can use the Bundle. If null or empty, the Bundle has no
              instructions.

          betas: This endpoint is in beta: requests must send
              `experimental-claude-tag-2026-10-21` in this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaBundleLimitExceededError:

          BetaCMEKNotRuledOutError:

          BetaCMEKOperationUnsupportedError:

          BetaAPIKeyScopeMissingError:

          BetaClaudeTagWritesNotEnabledError:

          BetaComplianceConfigurationRestrictedError:

          BetaOrganizationLevelScopedAPIKeyRequiredError:

          BetaRemoteSessionsNotEnabledError:
        """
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
            "/v1/organizations/claude_tag/bundles",
            body={
                "display_name": display_name,
                "description": description,
                "instructions": instructions,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.create",
                span_route="/v1/organizations/claude_tag/bundles",
                span_created_id="anthropic.organization.claude_tag.bundle.id",
            ),
            cast_to=BetaClaudeTagBundle,
        )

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
    ) -> BetaClaudeTagBundle:
        """Get one Bundle.

        What the Bundle grants is not returned. Get Bundle Plugins, Get
        Bundle Repositories, List Bundle Credentials, and List Bundle Domains return its
        Plugins, repositories, credentials (without any secret), and domains.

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
            path_template("/v1/organizations/claude_tag/bundles/{bundle_id}", bundle_id=bundle_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.retrieve",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}",
                span_attributes={"anthropic.organization.claude_tag.bundle.id": bundle_id},
            ),
            cast_to=BetaClaudeTagBundle,
        )

    def update(
        self,
        bundle_id: str,
        *,
        description: Optional[str] | Omit = omit,
        display_name: str | Omit = omit,
        instructions: Optional[str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundle:
        """Change a Bundle's name, description, or instructions.

        The update is partial: a
        field left out is unchanged. To clear `description` or `instructions`, send null
        or an empty string. The later of two updates wins. Sessions that start after the
        change use the new instructions; sessions already running keep the ones they
        started with. Some Bundles are managed in claude.ai, and an update of one
        returns 400.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          description: What the Bundle is for, up to 2,000 bytes (UTF-8). Leading and trailing white
              space is removed. Null or blank clears it.

          display_name: The Bundle's name: a single line of up to 200 bytes (UTF-8) that is not blank.
              Another Bundle can have the same name.

          instructions: Instructions for Claude, up to 10,000 bytes (UTF-8), added to the instructions
              of every session that can use the Bundle. Null or an empty string clears them.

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
            path_template("/v1/organizations/claude_tag/bundles/{bundle_id}", bundle_id=bundle_id),
            body={
                "description": description,
                "display_name": display_name,
                "instructions": instructions,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.update",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}",
                span_attributes={"anthropic.organization.claude_tag.bundle.id": bundle_id},
            ),
            cast_to=BetaClaudeTagBundle,
        )

    def list(
        self,
        *,
        limit: int | Omit = omit,
        page: str | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> SyncPageCursor[BetaClaudeTagBundle]:
        """List the organization's Bundles, newest first by `created_at`.

        A Bundle that
        Claude Tag manages for itself is not listed.

        Args:
          limit: Number of items to return per page, between 1 and 100. Defaults to 20.

          page: Opaque cursor from a previous response's `next_page`.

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
        return self._get_api_list(
            "/v1/organizations/claude_tag/bundles",
            page=SyncPageCursor[BetaClaudeTagBundle],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "limit": limit,
                    "page": page,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.list",
                span_route="/v1/organizations/claude_tag/bundles",
            ),
            model=BetaClaudeTagBundle,
        )


class AsyncBundles(AsyncAPIResource):
    @cached_property
    def plugins(self) -> AsyncPlugins:
        return AsyncPlugins(self._client)

    @cached_property
    def repositories(self) -> AsyncRepositories:
        return AsyncRepositories(self._client)

    @cached_property
    def credentials(self) -> AsyncCredentials:
        return AsyncCredentials(self._client)

    @cached_property
    def domains(self) -> AsyncDomains:
        return AsyncDomains(self._client)

    @cached_property
    def targets(self) -> AsyncTargets:
        return AsyncTargets(self._client)

    @cached_property
    def with_raw_response(self) -> AsyncBundlesWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncBundlesWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncBundlesWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncBundlesWithStreamingResponse(self)

    async def create(
        self,
        *,
        display_name: str,
        description: Optional[str] | Omit = omit,
        instructions: Optional[str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundle:
        """Create a Bundle.

        The new Bundle grants nothing and is not attached to anything.
        Two Bundles can have the same `display_name`, so sending the request again
        creates a second Bundle. After a timeout or a 5xx error, wait briefly, then list
        the Bundles before you send the request again. The request returns 400 if the
        organization already has 400 or more Bundles.

        Args:
          display_name: The Bundle's name: a single line of up to 200 bytes (UTF-8) that is not blank.
              Another Bundle can have the same name.

          description: What the Bundle is for, up to 2,000 bytes (UTF-8). Leading and trailing white
              space is removed. If null or blank, the Bundle has no description.

          instructions: Instructions for Claude, up to 10,000 bytes (UTF-8), added to the instructions
              of every session that can use the Bundle. If null or empty, the Bundle has no
              instructions.

          betas: This endpoint is in beta: requests must send
              `experimental-claude-tag-2026-10-21` in this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaBundleLimitExceededError:

          BetaCMEKNotRuledOutError:

          BetaCMEKOperationUnsupportedError:

          BetaAPIKeyScopeMissingError:

          BetaClaudeTagWritesNotEnabledError:

          BetaComplianceConfigurationRestrictedError:

          BetaOrganizationLevelScopedAPIKeyRequiredError:

          BetaRemoteSessionsNotEnabledError:
        """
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
            "/v1/organizations/claude_tag/bundles",
            body={
                "display_name": display_name,
                "description": description,
                "instructions": instructions,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.create",
                span_route="/v1/organizations/claude_tag/bundles",
                span_created_id="anthropic.organization.claude_tag.bundle.id",
            ),
            cast_to=BetaClaudeTagBundle,
        )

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
    ) -> BetaClaudeTagBundle:
        """Get one Bundle.

        What the Bundle grants is not returned. Get Bundle Plugins, Get
        Bundle Repositories, List Bundle Credentials, and List Bundle Domains return its
        Plugins, repositories, credentials (without any secret), and domains.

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
            path_template("/v1/organizations/claude_tag/bundles/{bundle_id}", bundle_id=bundle_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.retrieve",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}",
                span_attributes={"anthropic.organization.claude_tag.bundle.id": bundle_id},
            ),
            cast_to=BetaClaudeTagBundle,
        )

    async def update(
        self,
        bundle_id: str,
        *,
        description: Optional[str] | Omit = omit,
        display_name: str | Omit = omit,
        instructions: Optional[str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundle:
        """Change a Bundle's name, description, or instructions.

        The update is partial: a
        field left out is unchanged. To clear `description` or `instructions`, send null
        or an empty string. The later of two updates wins. Sessions that start after the
        change use the new instructions; sessions already running keep the ones they
        started with. Some Bundles are managed in claude.ai, and an update of one
        returns 400.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          description: What the Bundle is for, up to 2,000 bytes (UTF-8). Leading and trailing white
              space is removed. Null or blank clears it.

          display_name: The Bundle's name: a single line of up to 200 bytes (UTF-8) that is not blank.
              Another Bundle can have the same name.

          instructions: Instructions for Claude, up to 10,000 bytes (UTF-8), added to the instructions
              of every session that can use the Bundle. Null or an empty string clears them.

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
            path_template("/v1/organizations/claude_tag/bundles/{bundle_id}", bundle_id=bundle_id),
            body={
                "description": description,
                "display_name": display_name,
                "instructions": instructions,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.update",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}",
                span_attributes={"anthropic.organization.claude_tag.bundle.id": bundle_id},
            ),
            cast_to=BetaClaudeTagBundle,
        )

    def list(
        self,
        *,
        limit: int | Omit = omit,
        page: str | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncPaginator[BetaClaudeTagBundle, AsyncPageCursor[BetaClaudeTagBundle]]:
        """List the organization's Bundles, newest first by `created_at`.

        A Bundle that
        Claude Tag manages for itself is not listed.

        Args:
          limit: Number of items to return per page, between 1 and 100. Defaults to 20.

          page: Opaque cursor from a previous response's `next_page`.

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
        return self._get_api_list(
            "/v1/organizations/claude_tag/bundles",
            page=AsyncPageCursor[BetaClaudeTagBundle],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "limit": limit,
                    "page": page,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.list",
                span_route="/v1/organizations/claude_tag/bundles",
            ),
            model=BetaClaudeTagBundle,
        )


class BundlesWithRawResponse:
    def __init__(self, bundles: Bundles) -> None:
        self._bundles = bundles

        self.create = to_raw_response_wrapper(
            bundles.create,
        )
        self.retrieve = to_raw_response_wrapper(
            bundles.retrieve,
        )
        self.update = to_raw_response_wrapper(
            bundles.update,
        )
        self.list = to_raw_response_wrapper(
            bundles.list,
        )

    @cached_property
    def plugins(self) -> PluginsWithRawResponse:
        return PluginsWithRawResponse(self._bundles.plugins)

    @cached_property
    def repositories(self) -> RepositoriesWithRawResponse:
        return RepositoriesWithRawResponse(self._bundles.repositories)

    @cached_property
    def credentials(self) -> CredentialsWithRawResponse:
        return CredentialsWithRawResponse(self._bundles.credentials)

    @cached_property
    def domains(self) -> DomainsWithRawResponse:
        return DomainsWithRawResponse(self._bundles.domains)

    @cached_property
    def targets(self) -> TargetsWithRawResponse:
        return TargetsWithRawResponse(self._bundles.targets)


class AsyncBundlesWithRawResponse:
    def __init__(self, bundles: AsyncBundles) -> None:
        self._bundles = bundles

        self.create = async_to_raw_response_wrapper(
            bundles.create,
        )
        self.retrieve = async_to_raw_response_wrapper(
            bundles.retrieve,
        )
        self.update = async_to_raw_response_wrapper(
            bundles.update,
        )
        self.list = async_to_raw_response_wrapper(
            bundles.list,
        )

    @cached_property
    def plugins(self) -> AsyncPluginsWithRawResponse:
        return AsyncPluginsWithRawResponse(self._bundles.plugins)

    @cached_property
    def repositories(self) -> AsyncRepositoriesWithRawResponse:
        return AsyncRepositoriesWithRawResponse(self._bundles.repositories)

    @cached_property
    def credentials(self) -> AsyncCredentialsWithRawResponse:
        return AsyncCredentialsWithRawResponse(self._bundles.credentials)

    @cached_property
    def domains(self) -> AsyncDomainsWithRawResponse:
        return AsyncDomainsWithRawResponse(self._bundles.domains)

    @cached_property
    def targets(self) -> AsyncTargetsWithRawResponse:
        return AsyncTargetsWithRawResponse(self._bundles.targets)


class BundlesWithStreamingResponse:
    def __init__(self, bundles: Bundles) -> None:
        self._bundles = bundles

        self.create = to_streamed_response_wrapper(
            bundles.create,
        )
        self.retrieve = to_streamed_response_wrapper(
            bundles.retrieve,
        )
        self.update = to_streamed_response_wrapper(
            bundles.update,
        )
        self.list = to_streamed_response_wrapper(
            bundles.list,
        )

    @cached_property
    def plugins(self) -> PluginsWithStreamingResponse:
        return PluginsWithStreamingResponse(self._bundles.plugins)

    @cached_property
    def repositories(self) -> RepositoriesWithStreamingResponse:
        return RepositoriesWithStreamingResponse(self._bundles.repositories)

    @cached_property
    def credentials(self) -> CredentialsWithStreamingResponse:
        return CredentialsWithStreamingResponse(self._bundles.credentials)

    @cached_property
    def domains(self) -> DomainsWithStreamingResponse:
        return DomainsWithStreamingResponse(self._bundles.domains)

    @cached_property
    def targets(self) -> TargetsWithStreamingResponse:
        return TargetsWithStreamingResponse(self._bundles.targets)


class AsyncBundlesWithStreamingResponse:
    def __init__(self, bundles: AsyncBundles) -> None:
        self._bundles = bundles

        self.create = async_to_streamed_response_wrapper(
            bundles.create,
        )
        self.retrieve = async_to_streamed_response_wrapper(
            bundles.retrieve,
        )
        self.update = async_to_streamed_response_wrapper(
            bundles.update,
        )
        self.list = async_to_streamed_response_wrapper(
            bundles.list,
        )

    @cached_property
    def plugins(self) -> AsyncPluginsWithStreamingResponse:
        return AsyncPluginsWithStreamingResponse(self._bundles.plugins)

    @cached_property
    def repositories(self) -> AsyncRepositoriesWithStreamingResponse:
        return AsyncRepositoriesWithStreamingResponse(self._bundles.repositories)

    @cached_property
    def credentials(self) -> AsyncCredentialsWithStreamingResponse:
        return AsyncCredentialsWithStreamingResponse(self._bundles.credentials)

    @cached_property
    def domains(self) -> AsyncDomainsWithStreamingResponse:
        return AsyncDomainsWithStreamingResponse(self._bundles.domains)

    @cached_property
    def targets(self) -> AsyncTargetsWithStreamingResponse:
        return AsyncTargetsWithStreamingResponse(self._bundles.targets)
