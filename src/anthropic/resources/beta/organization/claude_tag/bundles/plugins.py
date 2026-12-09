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
from ......types.beta.organization.claude_tag.bundles.beta_claude_tag_bundle_plugins import BetaClaudeTagBundlePlugins

__all__ = ["Plugins", "AsyncPlugins"]


class Plugins(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> PluginsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return PluginsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> PluginsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return PluginsWithStreamingResponse(self)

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
    ) -> BetaClaudeTagBundlePlugins:
        """
        Get the identifiers of the Plugins a Bundle holds.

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
            path_template("/v1/organizations/claude_tag/bundles/{bundle_id}/plugins", bundle_id=bundle_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.plugins.retrieve",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/plugins",
                span_attributes={"anthropic.organization.claude_tag.bundle.id": bundle_id},
            ),
            cast_to=BetaClaudeTagBundlePlugins,
        )

    def update(
        self,
        bundle_id: str,
        *,
        plugin_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundlePlugins:
        """Replace the Plugins a Bundle holds.

        `plugin_ids` replaces the whole list, null
        or an empty list clears it, and leaving it out changes nothing. Each Plugin the
        update adds must be available to the organization; one the Bundle already holds
        can always be kept. The later of two updates wins. Some Bundles are managed in
        claude.ai, and an update of one returns 400.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          plugin_ids: The Plugins the Bundle is to hold, which replace the whole list. Each one the
              update adds is an identifier starting with `plugin_`, and entries the Bundle
              already holds can be sent back as they are. At most 200 distinct entries when
              the update adds one. Null or an empty list clears it.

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

          BetaPluginLimitExceededError:

          BetaPluginNotAvailableError:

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
            path_template("/v1/organizations/claude_tag/bundles/{bundle_id}/plugins", bundle_id=bundle_id),
            body={"plugin_ids": plugin_ids},
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.plugins.update",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/plugins",
                span_attributes={"anthropic.organization.claude_tag.bundle.id": bundle_id},
            ),
            cast_to=BetaClaudeTagBundlePlugins,
        )


class AsyncPlugins(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncPluginsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncPluginsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncPluginsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncPluginsWithStreamingResponse(self)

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
    ) -> BetaClaudeTagBundlePlugins:
        """
        Get the identifiers of the Plugins a Bundle holds.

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
            path_template("/v1/organizations/claude_tag/bundles/{bundle_id}/plugins", bundle_id=bundle_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.plugins.retrieve",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/plugins",
                span_attributes={"anthropic.organization.claude_tag.bundle.id": bundle_id},
            ),
            cast_to=BetaClaudeTagBundlePlugins,
        )

    async def update(
        self,
        bundle_id: str,
        *,
        plugin_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundlePlugins:
        """Replace the Plugins a Bundle holds.

        `plugin_ids` replaces the whole list, null
        or an empty list clears it, and leaving it out changes nothing. Each Plugin the
        update adds must be available to the organization; one the Bundle already holds
        can always be kept. The later of two updates wins. Some Bundles are managed in
        claude.ai, and an update of one returns 400.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          plugin_ids: The Plugins the Bundle is to hold, which replace the whole list. Each one the
              update adds is an identifier starting with `plugin_`, and entries the Bundle
              already holds can be sent back as they are. At most 200 distinct entries when
              the update adds one. Null or an empty list clears it.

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

          BetaPluginLimitExceededError:

          BetaPluginNotAvailableError:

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
            path_template("/v1/organizations/claude_tag/bundles/{bundle_id}/plugins", bundle_id=bundle_id),
            body={"plugin_ids": plugin_ids},
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.plugins.update",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/plugins",
                span_attributes={"anthropic.organization.claude_tag.bundle.id": bundle_id},
            ),
            cast_to=BetaClaudeTagBundlePlugins,
        )


class PluginsWithRawResponse:
    def __init__(self, plugins: Plugins) -> None:
        self._plugins = plugins

        self.retrieve = to_raw_response_wrapper(
            plugins.retrieve,
        )
        self.update = to_raw_response_wrapper(
            plugins.update,
        )


class AsyncPluginsWithRawResponse:
    def __init__(self, plugins: AsyncPlugins) -> None:
        self._plugins = plugins

        self.retrieve = async_to_raw_response_wrapper(
            plugins.retrieve,
        )
        self.update = async_to_raw_response_wrapper(
            plugins.update,
        )


class PluginsWithStreamingResponse:
    def __init__(self, plugins: Plugins) -> None:
        self._plugins = plugins

        self.retrieve = to_streamed_response_wrapper(
            plugins.retrieve,
        )
        self.update = to_streamed_response_wrapper(
            plugins.update,
        )


class AsyncPluginsWithStreamingResponse:
    def __init__(self, plugins: AsyncPlugins) -> None:
        self._plugins = plugins

        self.retrieve = async_to_streamed_response_wrapper(
            plugins.retrieve,
        )
        self.update = async_to_streamed_response_wrapper(
            plugins.update,
        )
