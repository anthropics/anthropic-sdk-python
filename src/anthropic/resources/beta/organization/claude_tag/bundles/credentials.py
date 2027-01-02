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
from ......pagination import SyncPageCursor, AsyncPageCursor
from ......_base_client import AsyncPaginator, make_request_options
from ......types.anthropic_beta_param import AnthropicBetaParam
from ......types.beta.organization.claude_tag.bundles.beta_claude_tag_bundle_credential import (
    BetaClaudeTagBundleCredential,
)
from ......types.beta.organization.claude_tag.bundles.beta_claude_tag_deleted_bundle_credential import (
    BetaClaudeTagDeletedBundleCredential,
)
from ......types.beta.organization.claude_tag.bundles.beta_claude_tag_bundle_credential_auth_param import (
    BetaClaudeTagBundleCredentialAuthParam,
)
from ......types.beta.organization.claude_tag.bundles.beta_claude_tag_bundle_credential_auth_update_param import (
    BetaClaudeTagBundleCredentialAuthUpdateParam,
)

__all__ = ["Credentials", "AsyncCredentials"]


class Credentials(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> CredentialsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return CredentialsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> CredentialsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return CredentialsWithStreamingResponse(self)

    def create(
        self,
        bundle_id: str,
        *,
        allowed_hosts: SequenceNotStr[str],
        auth: BetaClaudeTagBundleCredentialAuthParam,
        display_name: str,
        path_prefixes: Optional[SequenceNotStr[str]] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundleCredential:
        """Add a credential to a Bundle.

        Sessions that use the Bundle can then reach the
        credential's hosts and paths with any HTTP method. Claude Tag adds the
        credential to those requests. In an Anthropic-hosted environment, this does not
        apply to Claude's fetch tool or to API requests and Git operations on GitHub.
        The secret is not tried against the service, and no response returns it. The
        request can be sent again after a timeout or a 5xx: it returns 409 if the
        credential was stored.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          allowed_hosts: The hosts to send the credential to. 1 to 100 entries. An entry is a hostname,
              or `*.` followed by a domain.

          auth: How the credential authenticates.

          display_name: A single-line name, up to 255 characters.

          path_prefixes: The starts of the paths to send the credential to. Up to 8 entries of up to 128
              bytes, each starting with `/`. Null or an empty list allows every path.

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

          BetaCredentialAuthRequiredError:

          BetaCredentialHostNotAllowedError:

          BetaCredentialHostRestrictedError:

          BetaCredentialLimitExceededError:

          BetaAPIKeyScopeMissingError:

          BetaClaudeTagWritesNotEnabledError:

          BetaComplianceConfigurationRestrictedError:

          BetaOrganizationLevelScopedAPIKeyRequiredError:

          BetaRemoteSessionsNotEnabledError:

          BetaCredentialAlreadyExistsError:

          BetaCredentialHostInUseError:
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
            path_template("/v1/organizations/claude_tag/bundles/{bundle_id}/credentials", bundle_id=bundle_id),
            body={
                "allowed_hosts": allowed_hosts,
                "auth": auth,
                "display_name": display_name,
                "path_prefixes": path_prefixes,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.credentials.create",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/credentials",
                span_attributes={"anthropic.organization.claude_tag.bundle.id": bundle_id},
                span_created_id="anthropic.organization.claude_tag.bundle.credential.id",
            ),
            cast_to=BetaClaudeTagBundleCredential,
        )

    def retrieve(
        self,
        credential_id: str,
        *,
        bundle_id: str,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundleCredential:
        """Get one credential of a Bundle.

        No secret is returned.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          credential_id: The credential's identifier, starting with `apc_`.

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
        if not credential_id:
            raise ValueError(f"Expected a non-empty value for `credential_id` but received {credential_id!r}")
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
                "/v1/organizations/claude_tag/bundles/{bundle_id}/credentials/{credential_id}",
                bundle_id=bundle_id,
                credential_id=credential_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.credentials.retrieve",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/credentials/{credential_id}",
                span_attributes={
                    "anthropic.organization.claude_tag.bundle.id": bundle_id,
                    "anthropic.organization.claude_tag.bundle.credential.id": credential_id,
                },
            ),
            cast_to=BetaClaudeTagBundleCredential,
        )

    def update(
        self,
        credential_id: str,
        *,
        bundle_id: str,
        allowed_hosts: SequenceNotStr[str] | Omit = omit,
        auth: BetaClaudeTagBundleCredentialAuthUpdateParam | Omit = omit,
        display_name: str | Omit = omit,
        path_prefixes: Optional[SequenceNotStr[str]] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundleCredential:
        """Change a credential of a Bundle.

        It keeps its identifier. If any field is
        refused, no field is stored. A field left out is unchanged. You must include the
        secret if the update lets the credential match requests that it did not match
        before or changes a setting in `auth`. A credential whose `read_only` is true is
        changed in claude.ai.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          credential_id: The credential's identifier, starting with `apc_`.

          allowed_hosts: The hosts to send the credential to, as the whole list. 1 to 100 entries. An
              entry is a hostname, or `*.` followed by a domain.

          auth: How the credential authenticates. Its `type` must match the credential's. For
              `bearer` and `basic`, it replaces the whole object. For
              `gcp_service_account_key` and `oauth2_jwt_bearer`, a field left out is
              unchanged.

          display_name: A single-line name, up to 255 characters.

          path_prefixes: The starts of the paths to send the credential to, as the whole list. Up to 8
              entries of up to 128 bytes, each starting with `/`. Null or an empty list allows
              every path.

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

          BetaCredentialAuthRequiredError:

          BetaCredentialHostNotAllowedError:

          BetaCredentialHostRestrictedError:

          BetaCredentialLimitExceededError:

          BetaCredentialReadOnlyError:

          BetaAPIKeyScopeMissingError:

          BetaClaudeTagWritesNotEnabledError:

          BetaComplianceConfigurationRestrictedError:

          BetaOrganizationLevelScopedAPIKeyRequiredError:

          BetaRemoteSessionsNotEnabledError:

          BetaCredentialAlreadyExistsError:

          BetaCredentialHostInUseError:

          BetaSlackChannelSetUpSettingsConflictError:
        """
        if not bundle_id:
            raise ValueError(f"Expected a non-empty value for `bundle_id` but received {bundle_id!r}")
        if not credential_id:
            raise ValueError(f"Expected a non-empty value for `credential_id` but received {credential_id!r}")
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
                "/v1/organizations/claude_tag/bundles/{bundle_id}/credentials/{credential_id}",
                bundle_id=bundle_id,
                credential_id=credential_id,
            ),
            body={
                "allowed_hosts": allowed_hosts,
                "auth": auth,
                "display_name": display_name,
                "path_prefixes": path_prefixes,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.credentials.update",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/credentials/{credential_id}",
                span_attributes={
                    "anthropic.organization.claude_tag.bundle.id": bundle_id,
                    "anthropic.organization.claude_tag.bundle.credential.id": credential_id,
                },
            ),
            cast_to=BetaClaudeTagBundleCredential,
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
    ) -> SyncPageCursor[BetaClaudeTagBundleCredential]:
        """List the credentials a Bundle holds, newest first by `created_at`.

        No secret is
        returned.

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
            path_template("/v1/organizations/claude_tag/bundles/{bundle_id}/credentials", bundle_id=bundle_id),
            page=SyncPageCursor[BetaClaudeTagBundleCredential],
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
                span_name="anthropic.organization.claude_tag.bundles.credentials.list",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/credentials",
                span_attributes={"anthropic.organization.claude_tag.bundle.id": bundle_id},
            ),
            model=BetaClaudeTagBundleCredential,
        )

    def delete(
        self,
        credential_id: str,
        *,
        bundle_id: str,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagDeletedBundleCredential:
        """Delete a credential and the access to hosts that it gave.

        Claude Tag stops
        sending it within about a minute. This does not revoke the secret at the
        service. You cannot undo a deletion.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          credential_id: The credential's identifier, starting with `apc_`.

          betas: This endpoint is in beta: requests must send
              `experimental-claude-tag-2026-10-21` in this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaBundleAttachmentNotSupportedError:

          BetaBundleOnCallError:

          BetaCredentialReadOnlyError:

          BetaAPIKeyScopeMissingError:

          BetaClaudeTagCredentialsNotEnabledError:

          BetaClaudeTagWritesNotEnabledError:

          BetaComplianceConfigurationRestrictedError:

          BetaOrganizationLevelScopedAPIKeyRequiredError:

          BetaSlackChannelSetUpSettingsConflictError:
        """
        if not bundle_id:
            raise ValueError(f"Expected a non-empty value for `bundle_id` but received {bundle_id!r}")
        if not credential_id:
            raise ValueError(f"Expected a non-empty value for `credential_id` but received {credential_id!r}")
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
                "/v1/organizations/claude_tag/bundles/{bundle_id}/credentials/{credential_id}",
                bundle_id=bundle_id,
                credential_id=credential_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.credentials.delete",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/credentials/{credential_id}",
                span_attributes={
                    "anthropic.organization.claude_tag.bundle.id": bundle_id,
                    "anthropic.organization.claude_tag.bundle.credential.id": credential_id,
                },
            ),
            cast_to=BetaClaudeTagDeletedBundleCredential,
        )


class AsyncCredentials(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncCredentialsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncCredentialsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncCredentialsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncCredentialsWithStreamingResponse(self)

    async def create(
        self,
        bundle_id: str,
        *,
        allowed_hosts: SequenceNotStr[str],
        auth: BetaClaudeTagBundleCredentialAuthParam,
        display_name: str,
        path_prefixes: Optional[SequenceNotStr[str]] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundleCredential:
        """Add a credential to a Bundle.

        Sessions that use the Bundle can then reach the
        credential's hosts and paths with any HTTP method. Claude Tag adds the
        credential to those requests. In an Anthropic-hosted environment, this does not
        apply to Claude's fetch tool or to API requests and Git operations on GitHub.
        The secret is not tried against the service, and no response returns it. The
        request can be sent again after a timeout or a 5xx: it returns 409 if the
        credential was stored.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          allowed_hosts: The hosts to send the credential to. 1 to 100 entries. An entry is a hostname,
              or `*.` followed by a domain.

          auth: How the credential authenticates.

          display_name: A single-line name, up to 255 characters.

          path_prefixes: The starts of the paths to send the credential to. Up to 8 entries of up to 128
              bytes, each starting with `/`. Null or an empty list allows every path.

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

          BetaCredentialAuthRequiredError:

          BetaCredentialHostNotAllowedError:

          BetaCredentialHostRestrictedError:

          BetaCredentialLimitExceededError:

          BetaAPIKeyScopeMissingError:

          BetaClaudeTagWritesNotEnabledError:

          BetaComplianceConfigurationRestrictedError:

          BetaOrganizationLevelScopedAPIKeyRequiredError:

          BetaRemoteSessionsNotEnabledError:

          BetaCredentialAlreadyExistsError:

          BetaCredentialHostInUseError:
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
            path_template("/v1/organizations/claude_tag/bundles/{bundle_id}/credentials", bundle_id=bundle_id),
            body={
                "allowed_hosts": allowed_hosts,
                "auth": auth,
                "display_name": display_name,
                "path_prefixes": path_prefixes,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.credentials.create",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/credentials",
                span_attributes={"anthropic.organization.claude_tag.bundle.id": bundle_id},
                span_created_id="anthropic.organization.claude_tag.bundle.credential.id",
            ),
            cast_to=BetaClaudeTagBundleCredential,
        )

    async def retrieve(
        self,
        credential_id: str,
        *,
        bundle_id: str,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundleCredential:
        """Get one credential of a Bundle.

        No secret is returned.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          credential_id: The credential's identifier, starting with `apc_`.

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
        if not credential_id:
            raise ValueError(f"Expected a non-empty value for `credential_id` but received {credential_id!r}")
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
                "/v1/organizations/claude_tag/bundles/{bundle_id}/credentials/{credential_id}",
                bundle_id=bundle_id,
                credential_id=credential_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.credentials.retrieve",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/credentials/{credential_id}",
                span_attributes={
                    "anthropic.organization.claude_tag.bundle.id": bundle_id,
                    "anthropic.organization.claude_tag.bundle.credential.id": credential_id,
                },
            ),
            cast_to=BetaClaudeTagBundleCredential,
        )

    async def update(
        self,
        credential_id: str,
        *,
        bundle_id: str,
        allowed_hosts: SequenceNotStr[str] | Omit = omit,
        auth: BetaClaudeTagBundleCredentialAuthUpdateParam | Omit = omit,
        display_name: str | Omit = omit,
        path_prefixes: Optional[SequenceNotStr[str]] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagBundleCredential:
        """Change a credential of a Bundle.

        It keeps its identifier. If any field is
        refused, no field is stored. A field left out is unchanged. You must include the
        secret if the update lets the credential match requests that it did not match
        before or changes a setting in `auth`. A credential whose `read_only` is true is
        changed in claude.ai.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          credential_id: The credential's identifier, starting with `apc_`.

          allowed_hosts: The hosts to send the credential to, as the whole list. 1 to 100 entries. An
              entry is a hostname, or `*.` followed by a domain.

          auth: How the credential authenticates. Its `type` must match the credential's. For
              `bearer` and `basic`, it replaces the whole object. For
              `gcp_service_account_key` and `oauth2_jwt_bearer`, a field left out is
              unchanged.

          display_name: A single-line name, up to 255 characters.

          path_prefixes: The starts of the paths to send the credential to, as the whole list. Up to 8
              entries of up to 128 bytes, each starting with `/`. Null or an empty list allows
              every path.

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

          BetaCredentialAuthRequiredError:

          BetaCredentialHostNotAllowedError:

          BetaCredentialHostRestrictedError:

          BetaCredentialLimitExceededError:

          BetaCredentialReadOnlyError:

          BetaAPIKeyScopeMissingError:

          BetaClaudeTagWritesNotEnabledError:

          BetaComplianceConfigurationRestrictedError:

          BetaOrganizationLevelScopedAPIKeyRequiredError:

          BetaRemoteSessionsNotEnabledError:

          BetaCredentialAlreadyExistsError:

          BetaCredentialHostInUseError:

          BetaSlackChannelSetUpSettingsConflictError:
        """
        if not bundle_id:
            raise ValueError(f"Expected a non-empty value for `bundle_id` but received {bundle_id!r}")
        if not credential_id:
            raise ValueError(f"Expected a non-empty value for `credential_id` but received {credential_id!r}")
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
                "/v1/organizations/claude_tag/bundles/{bundle_id}/credentials/{credential_id}",
                bundle_id=bundle_id,
                credential_id=credential_id,
            ),
            body={
                "allowed_hosts": allowed_hosts,
                "auth": auth,
                "display_name": display_name,
                "path_prefixes": path_prefixes,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.credentials.update",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/credentials/{credential_id}",
                span_attributes={
                    "anthropic.organization.claude_tag.bundle.id": bundle_id,
                    "anthropic.organization.claude_tag.bundle.credential.id": credential_id,
                },
            ),
            cast_to=BetaClaudeTagBundleCredential,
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
    ) -> AsyncPaginator[BetaClaudeTagBundleCredential, AsyncPageCursor[BetaClaudeTagBundleCredential]]:
        """List the credentials a Bundle holds, newest first by `created_at`.

        No secret is
        returned.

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
            path_template("/v1/organizations/claude_tag/bundles/{bundle_id}/credentials", bundle_id=bundle_id),
            page=AsyncPageCursor[BetaClaudeTagBundleCredential],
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
                span_name="anthropic.organization.claude_tag.bundles.credentials.list",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/credentials",
                span_attributes={"anthropic.organization.claude_tag.bundle.id": bundle_id},
            ),
            model=BetaClaudeTagBundleCredential,
        )

    async def delete(
        self,
        credential_id: str,
        *,
        bundle_id: str,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaClaudeTagDeletedBundleCredential:
        """Delete a credential and the access to hosts that it gave.

        Claude Tag stops
        sending it within about a minute. This does not revoke the secret at the
        service. You cannot undo a deletion.

        Args:
          bundle_id: The Bundle's identifier, starting with `capp_`.

          credential_id: The credential's identifier, starting with `apc_`.

          betas: This endpoint is in beta: requests must send
              `experimental-claude-tag-2026-10-21` in this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaBundleAttachmentNotSupportedError:

          BetaBundleOnCallError:

          BetaCredentialReadOnlyError:

          BetaAPIKeyScopeMissingError:

          BetaClaudeTagCredentialsNotEnabledError:

          BetaClaudeTagWritesNotEnabledError:

          BetaComplianceConfigurationRestrictedError:

          BetaOrganizationLevelScopedAPIKeyRequiredError:

          BetaSlackChannelSetUpSettingsConflictError:
        """
        if not bundle_id:
            raise ValueError(f"Expected a non-empty value for `bundle_id` but received {bundle_id!r}")
        if not credential_id:
            raise ValueError(f"Expected a non-empty value for `credential_id` but received {credential_id!r}")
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
                "/v1/organizations/claude_tag/bundles/{bundle_id}/credentials/{credential_id}",
                bundle_id=bundle_id,
                credential_id=credential_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.claude_tag.bundles.credentials.delete",
                span_route="/v1/organizations/claude_tag/bundles/{bundle_id}/credentials/{credential_id}",
                span_attributes={
                    "anthropic.organization.claude_tag.bundle.id": bundle_id,
                    "anthropic.organization.claude_tag.bundle.credential.id": credential_id,
                },
            ),
            cast_to=BetaClaudeTagDeletedBundleCredential,
        )


class CredentialsWithRawResponse:
    def __init__(self, credentials: Credentials) -> None:
        self._credentials = credentials

        self.create = to_raw_response_wrapper(
            credentials.create,
        )
        self.retrieve = to_raw_response_wrapper(
            credentials.retrieve,
        )
        self.update = to_raw_response_wrapper(
            credentials.update,
        )
        self.list = to_raw_response_wrapper(
            credentials.list,
        )
        self.delete = to_raw_response_wrapper(
            credentials.delete,
        )


class AsyncCredentialsWithRawResponse:
    def __init__(self, credentials: AsyncCredentials) -> None:
        self._credentials = credentials

        self.create = async_to_raw_response_wrapper(
            credentials.create,
        )
        self.retrieve = async_to_raw_response_wrapper(
            credentials.retrieve,
        )
        self.update = async_to_raw_response_wrapper(
            credentials.update,
        )
        self.list = async_to_raw_response_wrapper(
            credentials.list,
        )
        self.delete = async_to_raw_response_wrapper(
            credentials.delete,
        )


class CredentialsWithStreamingResponse:
    def __init__(self, credentials: Credentials) -> None:
        self._credentials = credentials

        self.create = to_streamed_response_wrapper(
            credentials.create,
        )
        self.retrieve = to_streamed_response_wrapper(
            credentials.retrieve,
        )
        self.update = to_streamed_response_wrapper(
            credentials.update,
        )
        self.list = to_streamed_response_wrapper(
            credentials.list,
        )
        self.delete = to_streamed_response_wrapper(
            credentials.delete,
        )


class AsyncCredentialsWithStreamingResponse:
    def __init__(self, credentials: AsyncCredentials) -> None:
        self._credentials = credentials

        self.create = async_to_streamed_response_wrapper(
            credentials.create,
        )
        self.retrieve = async_to_streamed_response_wrapper(
            credentials.retrieve,
        )
        self.update = async_to_streamed_response_wrapper(
            credentials.update,
        )
        self.list = async_to_streamed_response_wrapper(
            credentials.list,
        )
        self.delete = async_to_streamed_response_wrapper(
            credentials.delete,
        )
