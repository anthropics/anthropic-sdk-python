from __future__ import annotations

from typing import List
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
from ......types.beta.organization.claude_tag.bundles.beta_claude_tag_bundle_domain import BetaClaudeTagBundleDomain
from ......types.beta.organization.claude_tag.bundles.beta_claude_tag_deleted_bundle_domain import (
    BetaClaudeTagDeletedBundleDomain,
)
from ......types.beta.organization.claude_tag.bundles.beta_claude_tag_bundle_domain_match_param import (
    BetaClaudeTagBundleDomainMatchParam,
)
from ......types.beta.organization.claude_tag.bundles.beta_claude_tag_bundle_domain_action_param import (
    BetaClaudeTagBundleDomainActionParam,
)
from ......types.beta.organization.claude_tag.bundles.beta_claude_tag_bundle_domain_match_update_param import (
    BetaClaudeTagBundleDomainMatchUpdateParam,
)

__all__ = ["Domains", "AsyncDomains"]


class Domains(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> DomainsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return DomainsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> DomainsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return DomainsWithStreamingResponse(self)

    def create(
        self,
        bundle_id: str,
        *,
        action: BetaClaudeTagBundleDomainActionParam,
        match: BetaClaudeTagBundleDomainMatchParam,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundleDomain:
        """Allow or block requests in the sessions that can use a Bundle.

        In an
        Anthropic-hosted environment, this does not apply to Claude's fetch tool or to
        API requests and Git operations on GitHub. A Bundle attached closer to the
        channel can override a block. Allowing a named host covers only `GET`, `HEAD`,
        and `OPTIONS` by default and stops other methods that only the environment
        allowed. The request can be sent again after a timeout or a 5xx: it returns 409
        if the Bundle Domain was stored.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          action: What happens to those requests.

          match: The requests to cover.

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

          BetaCredentialHostRestrictedError:

          BetaDomainLimitExceededError:

          BetaAPIKeyScopeMissingError:

          BetaClaudeTagWritesNotEnabledError:

          BetaComplianceConfigurationRestrictedError:

          BetaOrganizationLevelScopedAPIKeyRequiredError:

          BetaRemoteSessionsNotEnabledError:

          BetaDomainAlreadyExistsError:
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
            path_template("/v1/organizations/claude_tag/bundles/{bundle_id}/domains", bundle_id=bundle_id),
            body={
                "action": action,
                "match": match,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.domains.create",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/domains",
                span_attributes={"anthropic.organization.claude_tag.bundle.id": bundle_id},
                span_created_id="anthropic.organization.claude_tag.bundle.domain.id",
            ),
            cast_to=BetaClaudeTagBundleDomain,
        )

    def retrieve(
        self,
        domain_id: str,
        *,
        bundle_id: str,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundleDomain:
        """
        Get one Bundle Domain.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          domain_id: The Bundle Domain's identifier, starting with `apr_`.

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
        if not domain_id:
            raise ValueError(f"Expected a non-empty value for `domain_id` but received {domain_id!r}")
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
            path_template(
                "/v1/organizations/claude_tag/bundles/{bundle_id}/domains/{domain_id}",
                bundle_id=bundle_id,
                domain_id=domain_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.domains.retrieve",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/domains/{domain_id}",
                span_attributes={
                    "anthropic.organization.claude_tag.bundle.id": bundle_id,
                    "anthropic.organization.claude_tag.bundle.domain.id": domain_id,
                },
            ),
            cast_to=BetaClaudeTagBundleDomain,
        )

    def update(
        self,
        domain_id: str,
        *,
        bundle_id: str,
        action: BetaClaudeTagBundleDomainActionParam | Omit = omit,
        match: BetaClaudeTagBundleDomainMatchUpdateParam | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundleDomain:
        """Change a Bundle Domain.

        It keeps its identifier. A field left out is unchanged,
        also inside `match`. A change of `action` must also send `ports`, `methods`, and
        `path_patterns`.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          domain_id: The Bundle Domain's identifier, starting with `apr_`.

          action: What happens to those requests.

          match: The requests to cover.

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

          BetaCredentialHostRestrictedError:

          BetaDomainLimitExceededError:

          BetaDomainReadOnlyError:

          BetaAPIKeyScopeMissingError:

          BetaClaudeTagWritesNotEnabledError:

          BetaComplianceConfigurationRestrictedError:

          BetaOrganizationLevelScopedAPIKeyRequiredError:

          BetaRemoteSessionsNotEnabledError:

          BetaDomainAlreadyExistsError:

          BetaSlackChannelSetUpSettingsConflictError:
        """
        if not bundle_id:
            raise ValueError(f"Expected a non-empty value for `bundle_id` but received {bundle_id!r}")
        if not domain_id:
            raise ValueError(f"Expected a non-empty value for `domain_id` but received {domain_id!r}")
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
            path_template(
                "/v1/organizations/claude_tag/bundles/{bundle_id}/domains/{domain_id}",
                bundle_id=bundle_id,
                domain_id=domain_id,
            ),
            body={
                "action": action,
                "match": match,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.domains.update",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/domains/{domain_id}",
                span_attributes={
                    "anthropic.organization.claude_tag.bundle.id": bundle_id,
                    "anthropic.organization.claude_tag.bundle.domain.id": domain_id,
                },
            ),
            cast_to=BetaClaudeTagBundleDomain,
        )

    def list(
        self,
        bundle_id: str,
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
    ) -> SyncPageCursor[BetaClaudeTagBundleDomain]:
        """
        List the hosts that a Bundle allows or blocks, newest first by `created_at`.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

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
        return self._get_api_list(
            path_template("/v1/organizations/claude_tag/bundles/{bundle_id}/domains", bundle_id=bundle_id),
            page=SyncPageCursor[BetaClaudeTagBundleDomain],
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
                span_name="anthropic.organization.claude_tag.bundles.domains.list",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/domains",
                span_attributes={"anthropic.organization.claude_tag.bundle.id": bundle_id},
            ),
            model=BetaClaudeTagBundleDomain,
        )

    def delete(
        self,
        domain_id: str,
        *,
        bundle_id: str,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagDeletedBundleDomain:
        """Delete a Bundle Domain.

        Requests that it allowed or blocked are then decided by
        what else covers them.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          domain_id: The Bundle Domain's identifier, starting with `apr_`.

          betas: This endpoint is in beta: requests must send
              `experimental-claude-tag-2026-10-21` in this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaBundleAttachmentNotSupportedError:

          BetaBundleOnCallError:

          BetaDomainReadOnlyError:

          BetaAPIKeyScopeMissingError:

          BetaClaudeTagWritesNotEnabledError:

          BetaComplianceConfigurationRestrictedError:

          BetaOrganizationLevelScopedAPIKeyRequiredError:

          BetaSlackChannelSetUpSettingsConflictError:
        """
        if not bundle_id:
            raise ValueError(f"Expected a non-empty value for `bundle_id` but received {bundle_id!r}")
        if not domain_id:
            raise ValueError(f"Expected a non-empty value for `domain_id` but received {domain_id!r}")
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
        return self._delete(
            path_template(
                "/v1/organizations/claude_tag/bundles/{bundle_id}/domains/{domain_id}",
                bundle_id=bundle_id,
                domain_id=domain_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.domains.delete",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/domains/{domain_id}",
                span_attributes={
                    "anthropic.organization.claude_tag.bundle.id": bundle_id,
                    "anthropic.organization.claude_tag.bundle.domain.id": domain_id,
                },
            ),
            cast_to=BetaClaudeTagDeletedBundleDomain,
        )


class AsyncDomains(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncDomainsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncDomainsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncDomainsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncDomainsWithStreamingResponse(self)

    async def create(
        self,
        bundle_id: str,
        *,
        action: BetaClaudeTagBundleDomainActionParam,
        match: BetaClaudeTagBundleDomainMatchParam,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundleDomain:
        """Allow or block requests in the sessions that can use a Bundle.

        In an
        Anthropic-hosted environment, this does not apply to Claude's fetch tool or to
        API requests and Git operations on GitHub. A Bundle attached closer to the
        channel can override a block. Allowing a named host covers only `GET`, `HEAD`,
        and `OPTIONS` by default and stops other methods that only the environment
        allowed. The request can be sent again after a timeout or a 5xx: it returns 409
        if the Bundle Domain was stored.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          action: What happens to those requests.

          match: The requests to cover.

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

          BetaCredentialHostRestrictedError:

          BetaDomainLimitExceededError:

          BetaAPIKeyScopeMissingError:

          BetaClaudeTagWritesNotEnabledError:

          BetaComplianceConfigurationRestrictedError:

          BetaOrganizationLevelScopedAPIKeyRequiredError:

          BetaRemoteSessionsNotEnabledError:

          BetaDomainAlreadyExistsError:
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
            path_template("/v1/organizations/claude_tag/bundles/{bundle_id}/domains", bundle_id=bundle_id),
            body={
                "action": action,
                "match": match,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.domains.create",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/domains",
                span_attributes={"anthropic.organization.claude_tag.bundle.id": bundle_id},
                span_created_id="anthropic.organization.claude_tag.bundle.domain.id",
            ),
            cast_to=BetaClaudeTagBundleDomain,
        )

    async def retrieve(
        self,
        domain_id: str,
        *,
        bundle_id: str,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundleDomain:
        """
        Get one Bundle Domain.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          domain_id: The Bundle Domain's identifier, starting with `apr_`.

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
        if not domain_id:
            raise ValueError(f"Expected a non-empty value for `domain_id` but received {domain_id!r}")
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
            path_template(
                "/v1/organizations/claude_tag/bundles/{bundle_id}/domains/{domain_id}",
                bundle_id=bundle_id,
                domain_id=domain_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.domains.retrieve",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/domains/{domain_id}",
                span_attributes={
                    "anthropic.organization.claude_tag.bundle.id": bundle_id,
                    "anthropic.organization.claude_tag.bundle.domain.id": domain_id,
                },
            ),
            cast_to=BetaClaudeTagBundleDomain,
        )

    async def update(
        self,
        domain_id: str,
        *,
        bundle_id: str,
        action: BetaClaudeTagBundleDomainActionParam | Omit = omit,
        match: BetaClaudeTagBundleDomainMatchUpdateParam | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundleDomain:
        """Change a Bundle Domain.

        It keeps its identifier. A field left out is unchanged,
        also inside `match`. A change of `action` must also send `ports`, `methods`, and
        `path_patterns`.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          domain_id: The Bundle Domain's identifier, starting with `apr_`.

          action: What happens to those requests.

          match: The requests to cover.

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

          BetaCredentialHostRestrictedError:

          BetaDomainLimitExceededError:

          BetaDomainReadOnlyError:

          BetaAPIKeyScopeMissingError:

          BetaClaudeTagWritesNotEnabledError:

          BetaComplianceConfigurationRestrictedError:

          BetaOrganizationLevelScopedAPIKeyRequiredError:

          BetaRemoteSessionsNotEnabledError:

          BetaDomainAlreadyExistsError:

          BetaSlackChannelSetUpSettingsConflictError:
        """
        if not bundle_id:
            raise ValueError(f"Expected a non-empty value for `bundle_id` but received {bundle_id!r}")
        if not domain_id:
            raise ValueError(f"Expected a non-empty value for `domain_id` but received {domain_id!r}")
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
            path_template(
                "/v1/organizations/claude_tag/bundles/{bundle_id}/domains/{domain_id}",
                bundle_id=bundle_id,
                domain_id=domain_id,
            ),
            body={
                "action": action,
                "match": match,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.domains.update",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/domains/{domain_id}",
                span_attributes={
                    "anthropic.organization.claude_tag.bundle.id": bundle_id,
                    "anthropic.organization.claude_tag.bundle.domain.id": domain_id,
                },
            ),
            cast_to=BetaClaudeTagBundleDomain,
        )

    def list(
        self,
        bundle_id: str,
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
    ) -> AsyncPaginator[BetaClaudeTagBundleDomain, AsyncPageCursor[BetaClaudeTagBundleDomain]]:
        """
        List the hosts that a Bundle allows or blocks, newest first by `created_at`.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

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
        return self._get_api_list(
            path_template("/v1/organizations/claude_tag/bundles/{bundle_id}/domains", bundle_id=bundle_id),
            page=AsyncPageCursor[BetaClaudeTagBundleDomain],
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
                span_name="anthropic.organization.claude_tag.bundles.domains.list",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/domains",
                span_attributes={"anthropic.organization.claude_tag.bundle.id": bundle_id},
            ),
            model=BetaClaudeTagBundleDomain,
        )

    async def delete(
        self,
        domain_id: str,
        *,
        bundle_id: str,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagDeletedBundleDomain:
        """Delete a Bundle Domain.

        Requests that it allowed or blocked are then decided by
        what else covers them.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          domain_id: The Bundle Domain's identifier, starting with `apr_`.

          betas: This endpoint is in beta: requests must send
              `experimental-claude-tag-2026-10-21` in this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaBundleAttachmentNotSupportedError:

          BetaBundleOnCallError:

          BetaDomainReadOnlyError:

          BetaAPIKeyScopeMissingError:

          BetaClaudeTagWritesNotEnabledError:

          BetaComplianceConfigurationRestrictedError:

          BetaOrganizationLevelScopedAPIKeyRequiredError:

          BetaSlackChannelSetUpSettingsConflictError:
        """
        if not bundle_id:
            raise ValueError(f"Expected a non-empty value for `bundle_id` but received {bundle_id!r}")
        if not domain_id:
            raise ValueError(f"Expected a non-empty value for `domain_id` but received {domain_id!r}")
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
        return await self._delete(
            path_template(
                "/v1/organizations/claude_tag/bundles/{bundle_id}/domains/{domain_id}",
                bundle_id=bundle_id,
                domain_id=domain_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.domains.delete",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/domains/{domain_id}",
                span_attributes={
                    "anthropic.organization.claude_tag.bundle.id": bundle_id,
                    "anthropic.organization.claude_tag.bundle.domain.id": domain_id,
                },
            ),
            cast_to=BetaClaudeTagDeletedBundleDomain,
        )


class DomainsWithRawResponse:
    def __init__(self, domains: Domains) -> None:
        self._domains = domains

        self.create = to_raw_response_wrapper(
            domains.create,
        )
        self.retrieve = to_raw_response_wrapper(
            domains.retrieve,
        )
        self.update = to_raw_response_wrapper(
            domains.update,
        )
        self.list = to_raw_response_wrapper(
            domains.list,
        )
        self.delete = to_raw_response_wrapper(
            domains.delete,
        )


class AsyncDomainsWithRawResponse:
    def __init__(self, domains: AsyncDomains) -> None:
        self._domains = domains

        self.create = async_to_raw_response_wrapper(
            domains.create,
        )
        self.retrieve = async_to_raw_response_wrapper(
            domains.retrieve,
        )
        self.update = async_to_raw_response_wrapper(
            domains.update,
        )
        self.list = async_to_raw_response_wrapper(
            domains.list,
        )
        self.delete = async_to_raw_response_wrapper(
            domains.delete,
        )


class DomainsWithStreamingResponse:
    def __init__(self, domains: Domains) -> None:
        self._domains = domains

        self.create = to_streamed_response_wrapper(
            domains.create,
        )
        self.retrieve = to_streamed_response_wrapper(
            domains.retrieve,
        )
        self.update = to_streamed_response_wrapper(
            domains.update,
        )
        self.list = to_streamed_response_wrapper(
            domains.list,
        )
        self.delete = to_streamed_response_wrapper(
            domains.delete,
        )


class AsyncDomainsWithStreamingResponse:
    def __init__(self, domains: AsyncDomains) -> None:
        self._domains = domains

        self.create = async_to_streamed_response_wrapper(
            domains.create,
        )
        self.retrieve = async_to_streamed_response_wrapper(
            domains.retrieve,
        )
        self.update = async_to_streamed_response_wrapper(
            domains.update,
        )
        self.list = async_to_streamed_response_wrapper(
            domains.list,
        )
        self.delete = async_to_streamed_response_wrapper(
            domains.delete,
        )
