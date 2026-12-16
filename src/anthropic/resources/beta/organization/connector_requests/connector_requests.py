from __future__ import annotations

from typing import List, Optional
from itertools import chain

import httpx2

from ....._types import Body, Omit, Query, Headers, NotGiven, SequenceNotStr, omit, not_given
from ....._utils import is_given, path_template, strip_not_given
from .requesters import (
    Requesters,
    AsyncRequesters,
    RequestersWithRawResponse,
    AsyncRequestersWithRawResponse,
    RequestersWithStreamingResponse,
    AsyncRequestersWithStreamingResponse,
)
from ....._compat import cached_property
from ....._resource import SyncAPIResource, AsyncAPIResource
from ....._response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from .....pagination import SyncPageCursor, AsyncPageCursor
from ....._base_client import AsyncPaginator, make_request_options
from .....types.anthropic_beta_param import AnthropicBetaParam
from .....types.beta.organization.beta_connector_request import BetaConnectorRequest
from .....types.beta.organization.beta_connector_request_status import BetaConnectorRequestStatus

__all__ = ["ConnectorRequests", "AsyncConnectorRequests"]


class ConnectorRequests(SyncAPIResource):
    @cached_property
    def requesters(self) -> Requesters:
        return Requesters(self._client)

    @cached_property
    def with_raw_response(self) -> ConnectorRequestsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return ConnectorRequestsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> ConnectorRequestsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return ConnectorRequestsWithStreamingResponse(self)

    def retrieve(
        self,
        directory_connector_id: str,
        *,
        organization_id: Optional[str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaConnectorRequest:
        """
        Retrieve the organization's Connector Request for one directory connector.

        Returns `404` when no current member of the organization has asked for the
        connector.

        **Accepted credentials:** an Admin API key with the `read:connectors` or
        `read:org_audit` scope, or a Compliance Access Key with the
        `read:compliance_org_data` scope. That scope is accepted only while the
        Compliance API is enabled.

        Every request must include the beta header
        `anthropic-beta: ce-connectors-2026-09-16`. A request without it returns `404`,
        exactly as if the endpoint did not exist. The Connectors API is in beta and is
        available to Claude Enterprise organizations only. It is not available to Claude
        Platform (Claude Console) organizations, or to organizations with HIPAA
        readiness enabled.

        Args:
          directory_connector_id: ID of the connector's listing in the connector directory (prefixed `mcpd_`), the
              same ID as `directory_connector.id` on Connector Requests and Connector Request
              Blocks.

          organization_id: For a `read:compliance_org_data` or `read:org_audit` key created for all of a
              parent organization's linked organizations: a child organization of that parent
              to read instead of the organization the key was created in, given as the
              organization's UUID or its `org_`-prefixed ID. A value that is neither returns a
              400; an organization that is not a child of the key's parent, or where the
              Connectors API is not available, returns a 404. Any other key may pass only its
              own organization's ID here; another organization returns a 404. A key with no
              organization of its own must always pass `organization_id`.

          betas: This endpoint is in beta: requests must send `ce-connectors-2026-09-16` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaTooManyConnectorRequestsError:
        """
        if not directory_connector_id:
            raise ValueError(
                f"Expected a non-empty value for `directory_connector_id` but received {directory_connector_id!r}"
            )
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["ce-connectors-2026-09-16"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "ce-connectors-2026-09-16", **(extra_headers or {})}
        return self._get(
            path_template(
                "/v1/organizations/connector_requests/{directory_connector_id}",
                directory_connector_id=directory_connector_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={"organization_id": organization_id},
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connector_requests.retrieve",
                span_route="/v1/organizations/connector_requests/{directory_connector_id}",
                span_attributes={"anthropic.organization.connector_request.id": directory_connector_id},
            ),
            cast_to=BetaConnectorRequest,
        )

    def list(
        self,
        *,
        actor_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        directory_connector_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        limit: int | Omit = omit,
        organization_id: Optional[str] | Omit = omit,
        page: Optional[str] | Omit = omit,
        status: Optional[List[BetaConnectorRequestStatus]] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> SyncPageCursor[BetaConnectorRequest]:
        """
        List the organization's Connector Requests, the most recently requested first.

        A Connector Request gathers the requests that the organization's members make,
        in claude.ai's connector directory, for one connector. There is one per
        directory connector that a current member has asked for, identified by
        `directory_connector.id`, with no ID of its own. Its `status` is `pending` while
        any member is waiting for a decision, and otherwise reports the most recent
        decision, made through this API or by an owner in claude.ai. When a member asks
        again after a decision, the same Connector Request returns to `pending`. Only
        current members' requests count: when a member leaves, their requests stop
        counting, and a Connector Request with no requester left is no longer returned.

        Filters combine, and apply again on every page, so a Connector Request decided
        while you page through `status[]=pending` drops out of later pages, and one
        asked for again while you page can appear twice or be skipped. A recent decision
        or block change, made through this API or in claude.ai, may not show in reads
        right away.

        **Accepted credentials:** an Admin API key with the `read:connectors` or
        `read:org_audit` scope, or a Compliance Access Key with the
        `read:compliance_org_data` scope. That scope is accepted only while the
        Compliance API is enabled.

        Every request must include the beta header
        `anthropic-beta: ce-connectors-2026-09-16`. A request without it returns `404`,
        exactly as if the endpoint did not exist. The Connectors API is in beta and is
        available to Claude Enterprise organizations only. It is not available to Claude
        Platform (Claude Console) organizations, or to organizations with HIPAA
        readiness enabled.

        Args:
          actor_ids: Only the Connector Requests these members asked for (user IDs, prefixed
              `user_`); at most 100.

          directory_connector_ids: Only the Connector Requests for these directory connectors (prefixed `mcpd_`);
              at most 100.

          limit: Page size; default 20, max 100.

          organization_id: For a `read:compliance_org_data` or `read:org_audit` key created for all of a
              parent organization's linked organizations: a child organization of that parent
              to read instead of the organization the key was created in, given as the
              organization's UUID or its `org_`-prefixed ID. A value that is neither returns a
              400; an organization that is not a child of the key's parent, or where the
              Connectors API is not available, returns a 404. Any other key may pass only its
              own organization's ID here; another organization returns a 404. A key with no
              organization of its own must always pass `organization_id`.

          page: Opaque cursor from a previous response's `next_page`.

          status: Only Connector Requests with these statuses. Omit for all.

          betas: This endpoint is in beta: requests must send `ce-connectors-2026-09-16` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaTooManyConnectorRequestsError:
        """
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["ce-connectors-2026-09-16"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "ce-connectors-2026-09-16", **(extra_headers or {})}
        return self._get_api_list(
            "/v1/organizations/connector_requests",
            page=SyncPageCursor[BetaConnectorRequest],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "actor_ids": actor_ids,
                    "directory_connector_ids": directory_connector_ids,
                    "limit": limit,
                    "organization_id": organization_id,
                    "page": page,
                    "status": status,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connector_requests.list",
                span_route="/v1/organizations/connector_requests",
            ),
            model=BetaConnectorRequest,
        )

    def approve(
        self,
        directory_connector_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaConnectorRequest:
        """
        Approve the organization's Connector Request for one directory connector: enable
        the connector for the organization and approve every member waiting on it.

        The connector is enabled exactly as when an owner enables it in claude.ai with
        no options: under the listing's name and URL, without managed sign-in, and with
        no RBAC Role assignment, so members whose role grants all connectors can use it
        at once. Every waiting member is approved, with this key as `resolved_by` and
        one new `resolution_id`, any Connector Request Block on the connector is
        removed, and the returned Connector Request's `connector_id` is the enabled
        Connector's ID. If the organization already has a Connector for the listing,
        nothing is created and the members are approved against it.

        The call is accepted while the Connector Request is `pending` or `approved`.
        While it is `approved` and the organization still has the Connector, the call
        enables nothing and only removes any block. While it is `denied`, the call
        returns a `400` with error code `connector_request_denied`, because enabling a
        connector with nobody waiting would leave the status `denied`. Enable the
        connector in claude.ai's settings instead, or remove any Connector Request Block
        and approve after a member asks again.

        Some connectors cannot be enabled through this API while the organization has no
        Connector for the listing, and return a `400`: one that needs input at enable
        time that only claude.ai's settings can take (`connector_requires_setup`, whose
        `details.setup` says which input), one the organization enabled earlier and has
        since removed (`connector_previously_removed`), any connector while the
        organization must accept legal terms each time it enables one
        (`legal_attestation_required`), and one that cannot be enabled in claude.ai
        either (`connector_unavailable`). In the first three cases an owner can enable
        the connector in claude.ai, which approves this request; in the last, deny the
        request so that the members waiting on it are answered. Approvals that enable a
        connector are also rate limited for each organization, beyond the Admin API's
        request limits, and a `429` means nothing changed.

        Approving is done in steps that each take effect on their own. A `503` means the
        call may have stopped part of the way: a Connector it enabled stays enabled,
        members it approved stay approved, and repeating the call finishes it. A `503`
        with error code `block_not_removed` means that everything but removing the block
        was done. Repeat the call, or delete the Connector Request Block, to finish.

        **Accepted credentials:** an Admin API key with the `write:connector_requests`
        scope.

        Every request must include the beta header
        `anthropic-beta: ce-connectors-2026-09-16`. A request without it returns `404`,
        exactly as if the endpoint did not exist. The Connectors API is in beta and is
        available to Claude Enterprise organizations only. It is not available to Claude
        Platform (Claude Console) organizations, or to organizations with HIPAA
        readiness enabled.

        Args:
          directory_connector_id: ID of the connector's listing in the connector directory (prefixed `mcpd_`), the
              same ID as `directory_connector.id` on Connector Requests and Connector Request
              Blocks.

          betas: This endpoint is in beta: requests must send `ce-connectors-2026-09-16` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          CMEKKeyDisabledError:

          BetaConnectorPreviouslyRemovedError:

          BetaConnectorRequestDeniedError:

          BetaConnectorRequiresSetupError:

          BetaConnectorUnavailableError:

          BetaLegalAttestationRequiredError:

          BetaTooManyConnectorRequestsError:

          SandboxEgressRestrictedError:

          BetaBlockNotRemovedError:
        """
        if not directory_connector_id:
            raise ValueError(
                f"Expected a non-empty value for `directory_connector_id` but received {directory_connector_id!r}"
            )
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["ce-connectors-2026-09-16"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "ce-connectors-2026-09-16", **(extra_headers or {})}
        return self._post(
            path_template(
                "/v1/organizations/connector_requests/{directory_connector_id}/approve",
                directory_connector_id=directory_connector_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connector_requests.approve",
                span_route="/v1/organizations/connector_requests/{directory_connector_id}/approve",
                span_attributes={"anthropic.organization.connector_request.id": directory_connector_id},
            ),
            cast_to=BetaConnectorRequest,
        )

    def deny(
        self,
        directory_connector_id: str,
        *,
        block: bool | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaConnectorRequest:
        """
        Deny the organization's Connector Request for one directory connector: every
        member waiting on it is denied, and with `block` the connector is also blocked,
        so that members can no longer ask for it.

        The denial uses this key as `resolved_by` and one new `resolution_id`. Members
        are not emailed, and claude.ai shows them the outcome. The call is also accepted
        as a retry while the Connector Request is `denied`, and then sets the block if
        `block` is true and no block is set yet. While the Connector Request is
        `approved`, the call returns a `400` with error code
        `connector_request_approved`. Set a Connector Request Block instead if members
        should not be able to ask for the connector again.

        Denying is done in steps that each take effect on their own. A `503` means the
        call may have stopped part of the way: members it denied stay denied, and
        repeating the call finishes it. A `503` with error code `block_not_recorded`
        means that the members were denied but the block was not recorded. Repeat the
        call to finish.

        **Accepted credentials:** an Admin API key with the `write:connector_requests`
        scope.

        Every request must include the beta header
        `anthropic-beta: ce-connectors-2026-09-16`. A request without it returns `404`,
        exactly as if the endpoint did not exist. The Connectors API is in beta and is
        available to Claude Enterprise organizations only. It is not available to Claude
        Platform (Claude Console) organizations, or to organizations with HIPAA
        readiness enabled.

        Args:
          directory_connector_id: ID of the connector's listing in the connector directory (prefixed `mcpd_`), the
              same ID as `directory_connector.id` on Connector Requests and Connector Request
              Blocks.

          block: Also set a Connector Request Block on the connector, so that members can no
              longer ask for it. Defaults to `false`.

          betas: This endpoint is in beta: requests must send `ce-connectors-2026-09-16` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaConnectorRequestApprovedError:

          BetaTooManyConnectorRequestsError:

          SandboxEgressRestrictedError:

          BetaBlockNotRecordedError:
        """
        if not directory_connector_id:
            raise ValueError(
                f"Expected a non-empty value for `directory_connector_id` but received {directory_connector_id!r}"
            )
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["ce-connectors-2026-09-16"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "ce-connectors-2026-09-16", **(extra_headers or {})}
        return self._post(
            path_template(
                "/v1/organizations/connector_requests/{directory_connector_id}/deny",
                directory_connector_id=directory_connector_id,
            ),
            body={"block": block},
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connector_requests.deny",
                span_route="/v1/organizations/connector_requests/{directory_connector_id}/deny",
                span_attributes={"anthropic.organization.connector_request.id": directory_connector_id},
            ),
            cast_to=BetaConnectorRequest,
        )


class AsyncConnectorRequests(AsyncAPIResource):
    @cached_property
    def requesters(self) -> AsyncRequesters:
        return AsyncRequesters(self._client)

    @cached_property
    def with_raw_response(self) -> AsyncConnectorRequestsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncConnectorRequestsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncConnectorRequestsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncConnectorRequestsWithStreamingResponse(self)

    async def retrieve(
        self,
        directory_connector_id: str,
        *,
        organization_id: Optional[str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaConnectorRequest:
        """
        Retrieve the organization's Connector Request for one directory connector.

        Returns `404` when no current member of the organization has asked for the
        connector.

        **Accepted credentials:** an Admin API key with the `read:connectors` or
        `read:org_audit` scope, or a Compliance Access Key with the
        `read:compliance_org_data` scope. That scope is accepted only while the
        Compliance API is enabled.

        Every request must include the beta header
        `anthropic-beta: ce-connectors-2026-09-16`. A request without it returns `404`,
        exactly as if the endpoint did not exist. The Connectors API is in beta and is
        available to Claude Enterprise organizations only. It is not available to Claude
        Platform (Claude Console) organizations, or to organizations with HIPAA
        readiness enabled.

        Args:
          directory_connector_id: ID of the connector's listing in the connector directory (prefixed `mcpd_`), the
              same ID as `directory_connector.id` on Connector Requests and Connector Request
              Blocks.

          organization_id: For a `read:compliance_org_data` or `read:org_audit` key created for all of a
              parent organization's linked organizations: a child organization of that parent
              to read instead of the organization the key was created in, given as the
              organization's UUID or its `org_`-prefixed ID. A value that is neither returns a
              400; an organization that is not a child of the key's parent, or where the
              Connectors API is not available, returns a 404. Any other key may pass only its
              own organization's ID here; another organization returns a 404. A key with no
              organization of its own must always pass `organization_id`.

          betas: This endpoint is in beta: requests must send `ce-connectors-2026-09-16` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaTooManyConnectorRequestsError:
        """
        if not directory_connector_id:
            raise ValueError(
                f"Expected a non-empty value for `directory_connector_id` but received {directory_connector_id!r}"
            )
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["ce-connectors-2026-09-16"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "ce-connectors-2026-09-16", **(extra_headers or {})}
        return await self._get(
            path_template(
                "/v1/organizations/connector_requests/{directory_connector_id}",
                directory_connector_id=directory_connector_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={"organization_id": organization_id},
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connector_requests.retrieve",
                span_route="/v1/organizations/connector_requests/{directory_connector_id}",
                span_attributes={"anthropic.organization.connector_request.id": directory_connector_id},
            ),
            cast_to=BetaConnectorRequest,
        )

    def list(
        self,
        *,
        actor_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        directory_connector_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        limit: int | Omit = omit,
        organization_id: Optional[str] | Omit = omit,
        page: Optional[str] | Omit = omit,
        status: Optional[List[BetaConnectorRequestStatus]] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncPaginator[BetaConnectorRequest, AsyncPageCursor[BetaConnectorRequest]]:
        """
        List the organization's Connector Requests, the most recently requested first.

        A Connector Request gathers the requests that the organization's members make,
        in claude.ai's connector directory, for one connector. There is one per
        directory connector that a current member has asked for, identified by
        `directory_connector.id`, with no ID of its own. Its `status` is `pending` while
        any member is waiting for a decision, and otherwise reports the most recent
        decision, made through this API or by an owner in claude.ai. When a member asks
        again after a decision, the same Connector Request returns to `pending`. Only
        current members' requests count: when a member leaves, their requests stop
        counting, and a Connector Request with no requester left is no longer returned.

        Filters combine, and apply again on every page, so a Connector Request decided
        while you page through `status[]=pending` drops out of later pages, and one
        asked for again while you page can appear twice or be skipped. A recent decision
        or block change, made through this API or in claude.ai, may not show in reads
        right away.

        **Accepted credentials:** an Admin API key with the `read:connectors` or
        `read:org_audit` scope, or a Compliance Access Key with the
        `read:compliance_org_data` scope. That scope is accepted only while the
        Compliance API is enabled.

        Every request must include the beta header
        `anthropic-beta: ce-connectors-2026-09-16`. A request without it returns `404`,
        exactly as if the endpoint did not exist. The Connectors API is in beta and is
        available to Claude Enterprise organizations only. It is not available to Claude
        Platform (Claude Console) organizations, or to organizations with HIPAA
        readiness enabled.

        Args:
          actor_ids: Only the Connector Requests these members asked for (user IDs, prefixed
              `user_`); at most 100.

          directory_connector_ids: Only the Connector Requests for these directory connectors (prefixed `mcpd_`);
              at most 100.

          limit: Page size; default 20, max 100.

          organization_id: For a `read:compliance_org_data` or `read:org_audit` key created for all of a
              parent organization's linked organizations: a child organization of that parent
              to read instead of the organization the key was created in, given as the
              organization's UUID or its `org_`-prefixed ID. A value that is neither returns a
              400; an organization that is not a child of the key's parent, or where the
              Connectors API is not available, returns a 404. Any other key may pass only its
              own organization's ID here; another organization returns a 404. A key with no
              organization of its own must always pass `organization_id`.

          page: Opaque cursor from a previous response's `next_page`.

          status: Only Connector Requests with these statuses. Omit for all.

          betas: This endpoint is in beta: requests must send `ce-connectors-2026-09-16` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaTooManyConnectorRequestsError:
        """
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["ce-connectors-2026-09-16"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "ce-connectors-2026-09-16", **(extra_headers or {})}
        return self._get_api_list(
            "/v1/organizations/connector_requests",
            page=AsyncPageCursor[BetaConnectorRequest],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "actor_ids": actor_ids,
                    "directory_connector_ids": directory_connector_ids,
                    "limit": limit,
                    "organization_id": organization_id,
                    "page": page,
                    "status": status,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connector_requests.list",
                span_route="/v1/organizations/connector_requests",
            ),
            model=BetaConnectorRequest,
        )

    async def approve(
        self,
        directory_connector_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaConnectorRequest:
        """
        Approve the organization's Connector Request for one directory connector: enable
        the connector for the organization and approve every member waiting on it.

        The connector is enabled exactly as when an owner enables it in claude.ai with
        no options: under the listing's name and URL, without managed sign-in, and with
        no RBAC Role assignment, so members whose role grants all connectors can use it
        at once. Every waiting member is approved, with this key as `resolved_by` and
        one new `resolution_id`, any Connector Request Block on the connector is
        removed, and the returned Connector Request's `connector_id` is the enabled
        Connector's ID. If the organization already has a Connector for the listing,
        nothing is created and the members are approved against it.

        The call is accepted while the Connector Request is `pending` or `approved`.
        While it is `approved` and the organization still has the Connector, the call
        enables nothing and only removes any block. While it is `denied`, the call
        returns a `400` with error code `connector_request_denied`, because enabling a
        connector with nobody waiting would leave the status `denied`. Enable the
        connector in claude.ai's settings instead, or remove any Connector Request Block
        and approve after a member asks again.

        Some connectors cannot be enabled through this API while the organization has no
        Connector for the listing, and return a `400`: one that needs input at enable
        time that only claude.ai's settings can take (`connector_requires_setup`, whose
        `details.setup` says which input), one the organization enabled earlier and has
        since removed (`connector_previously_removed`), any connector while the
        organization must accept legal terms each time it enables one
        (`legal_attestation_required`), and one that cannot be enabled in claude.ai
        either (`connector_unavailable`). In the first three cases an owner can enable
        the connector in claude.ai, which approves this request; in the last, deny the
        request so that the members waiting on it are answered. Approvals that enable a
        connector are also rate limited for each organization, beyond the Admin API's
        request limits, and a `429` means nothing changed.

        Approving is done in steps that each take effect on their own. A `503` means the
        call may have stopped part of the way: a Connector it enabled stays enabled,
        members it approved stay approved, and repeating the call finishes it. A `503`
        with error code `block_not_removed` means that everything but removing the block
        was done. Repeat the call, or delete the Connector Request Block, to finish.

        **Accepted credentials:** an Admin API key with the `write:connector_requests`
        scope.

        Every request must include the beta header
        `anthropic-beta: ce-connectors-2026-09-16`. A request without it returns `404`,
        exactly as if the endpoint did not exist. The Connectors API is in beta and is
        available to Claude Enterprise organizations only. It is not available to Claude
        Platform (Claude Console) organizations, or to organizations with HIPAA
        readiness enabled.

        Args:
          directory_connector_id: ID of the connector's listing in the connector directory (prefixed `mcpd_`), the
              same ID as `directory_connector.id` on Connector Requests and Connector Request
              Blocks.

          betas: This endpoint is in beta: requests must send `ce-connectors-2026-09-16` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          CMEKKeyDisabledError:

          BetaConnectorPreviouslyRemovedError:

          BetaConnectorRequestDeniedError:

          BetaConnectorRequiresSetupError:

          BetaConnectorUnavailableError:

          BetaLegalAttestationRequiredError:

          BetaTooManyConnectorRequestsError:

          SandboxEgressRestrictedError:

          BetaBlockNotRemovedError:
        """
        if not directory_connector_id:
            raise ValueError(
                f"Expected a non-empty value for `directory_connector_id` but received {directory_connector_id!r}"
            )
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["ce-connectors-2026-09-16"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "ce-connectors-2026-09-16", **(extra_headers or {})}
        return await self._post(
            path_template(
                "/v1/organizations/connector_requests/{directory_connector_id}/approve",
                directory_connector_id=directory_connector_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connector_requests.approve",
                span_route="/v1/organizations/connector_requests/{directory_connector_id}/approve",
                span_attributes={"anthropic.organization.connector_request.id": directory_connector_id},
            ),
            cast_to=BetaConnectorRequest,
        )

    async def deny(
        self,
        directory_connector_id: str,
        *,
        block: bool | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaConnectorRequest:
        """
        Deny the organization's Connector Request for one directory connector: every
        member waiting on it is denied, and with `block` the connector is also blocked,
        so that members can no longer ask for it.

        The denial uses this key as `resolved_by` and one new `resolution_id`. Members
        are not emailed, and claude.ai shows them the outcome. The call is also accepted
        as a retry while the Connector Request is `denied`, and then sets the block if
        `block` is true and no block is set yet. While the Connector Request is
        `approved`, the call returns a `400` with error code
        `connector_request_approved`. Set a Connector Request Block instead if members
        should not be able to ask for the connector again.

        Denying is done in steps that each take effect on their own. A `503` means the
        call may have stopped part of the way: members it denied stay denied, and
        repeating the call finishes it. A `503` with error code `block_not_recorded`
        means that the members were denied but the block was not recorded. Repeat the
        call to finish.

        **Accepted credentials:** an Admin API key with the `write:connector_requests`
        scope.

        Every request must include the beta header
        `anthropic-beta: ce-connectors-2026-09-16`. A request without it returns `404`,
        exactly as if the endpoint did not exist. The Connectors API is in beta and is
        available to Claude Enterprise organizations only. It is not available to Claude
        Platform (Claude Console) organizations, or to organizations with HIPAA
        readiness enabled.

        Args:
          directory_connector_id: ID of the connector's listing in the connector directory (prefixed `mcpd_`), the
              same ID as `directory_connector.id` on Connector Requests and Connector Request
              Blocks.

          block: Also set a Connector Request Block on the connector, so that members can no
              longer ask for it. Defaults to `false`.

          betas: This endpoint is in beta: requests must send `ce-connectors-2026-09-16` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaConnectorRequestApprovedError:

          BetaTooManyConnectorRequestsError:

          SandboxEgressRestrictedError:

          BetaBlockNotRecordedError:
        """
        if not directory_connector_id:
            raise ValueError(
                f"Expected a non-empty value for `directory_connector_id` but received {directory_connector_id!r}"
            )
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["ce-connectors-2026-09-16"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "ce-connectors-2026-09-16", **(extra_headers or {})}
        return await self._post(
            path_template(
                "/v1/organizations/connector_requests/{directory_connector_id}/deny",
                directory_connector_id=directory_connector_id,
            ),
            body={"block": block},
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connector_requests.deny",
                span_route="/v1/organizations/connector_requests/{directory_connector_id}/deny",
                span_attributes={"anthropic.organization.connector_request.id": directory_connector_id},
            ),
            cast_to=BetaConnectorRequest,
        )


class ConnectorRequestsWithRawResponse:
    def __init__(self, connector_requests: ConnectorRequests) -> None:
        self._connector_requests = connector_requests

        self.retrieve = to_raw_response_wrapper(
            connector_requests.retrieve,
        )
        self.list = to_raw_response_wrapper(
            connector_requests.list,
        )
        self.approve = to_raw_response_wrapper(
            connector_requests.approve,
        )
        self.deny = to_raw_response_wrapper(
            connector_requests.deny,
        )

    @cached_property
    def requesters(self) -> RequestersWithRawResponse:
        return RequestersWithRawResponse(self._connector_requests.requesters)


class AsyncConnectorRequestsWithRawResponse:
    def __init__(self, connector_requests: AsyncConnectorRequests) -> None:
        self._connector_requests = connector_requests

        self.retrieve = async_to_raw_response_wrapper(
            connector_requests.retrieve,
        )
        self.list = async_to_raw_response_wrapper(
            connector_requests.list,
        )
        self.approve = async_to_raw_response_wrapper(
            connector_requests.approve,
        )
        self.deny = async_to_raw_response_wrapper(
            connector_requests.deny,
        )

    @cached_property
    def requesters(self) -> AsyncRequestersWithRawResponse:
        return AsyncRequestersWithRawResponse(self._connector_requests.requesters)


class ConnectorRequestsWithStreamingResponse:
    def __init__(self, connector_requests: ConnectorRequests) -> None:
        self._connector_requests = connector_requests

        self.retrieve = to_streamed_response_wrapper(
            connector_requests.retrieve,
        )
        self.list = to_streamed_response_wrapper(
            connector_requests.list,
        )
        self.approve = to_streamed_response_wrapper(
            connector_requests.approve,
        )
        self.deny = to_streamed_response_wrapper(
            connector_requests.deny,
        )

    @cached_property
    def requesters(self) -> RequestersWithStreamingResponse:
        return RequestersWithStreamingResponse(self._connector_requests.requesters)


class AsyncConnectorRequestsWithStreamingResponse:
    def __init__(self, connector_requests: AsyncConnectorRequests) -> None:
        self._connector_requests = connector_requests

        self.retrieve = async_to_streamed_response_wrapper(
            connector_requests.retrieve,
        )
        self.list = async_to_streamed_response_wrapper(
            connector_requests.list,
        )
        self.approve = async_to_streamed_response_wrapper(
            connector_requests.approve,
        )
        self.deny = async_to_streamed_response_wrapper(
            connector_requests.deny,
        )

    @cached_property
    def requesters(self) -> AsyncRequestersWithStreamingResponse:
        return AsyncRequestersWithStreamingResponse(self._connector_requests.requesters)
