from __future__ import annotations

from typing import List, Optional
from itertools import chain

import httpx2

from ....._types import Body, Omit, Query, Headers, NotGiven, SequenceNotStr, omit, not_given
from ....._utils import is_given, path_template, strip_not_given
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
from .....types.beta.organization.beta_connector_request_status import BetaConnectorRequestStatus
from .....types.beta.organization.connector_requests.beta_connector_request_requester import (
    BetaConnectorRequestRequester,
)

__all__ = ["Requesters", "AsyncRequesters"]


class Requesters(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> RequestersWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return RequestersWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> RequestersWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return RequestersWithStreamingResponse(self)

    def list(
        self,
        directory_connector_id: str,
        *,
        actor_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        limit: int | Omit = omit,
        organization_id: Optional[str] | Omit = omit,
        page: Optional[str] | Omit = omit,
        resolution_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        status: Optional[List[BetaConnectorRequestStatus]] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> SyncPageCursor[BetaConnectorRequestRequester]:
        """
        List the members who asked for one directory connector, one entry per request,
        newest first.

        A member who asked again after a decision has one entry per request, and only
        current members' requests are listed. The entries that one decision answered
        share its `resolution_id`, so filter by `resolution_ids[]` to list the members
        one decision answered. Returns `404` when no current member of the organization
        has asked for the connector.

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

          actor_ids: Only these members' requests (user IDs, prefixed `user_`); at most 100.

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

          resolution_ids: Only the requests these decisions answered (`resolution_id` values, prefixed
              `rsln_`); at most 100.

          status: Only requests with these statuses. Omit for all.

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
        return self._get_api_list(
            path_template(
                "/v1/organizations/connector_requests/{directory_connector_id}/requesters",
                directory_connector_id=directory_connector_id,
            ),
            page=SyncPageCursor[BetaConnectorRequestRequester],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "actor_ids": actor_ids,
                    "limit": limit,
                    "organization_id": organization_id,
                    "page": page,
                    "resolution_ids": resolution_ids,
                    "status": status,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connector_requests.requesters.list",
                span_route="/v1/organizations/connector_requests/{directory_connector_id}/requesters",
                span_attributes={"anthropic.organization.connector_request.id": directory_connector_id},
            ),
            model=BetaConnectorRequestRequester,
        )


class AsyncRequesters(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncRequestersWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncRequestersWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncRequestersWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncRequestersWithStreamingResponse(self)

    def list(
        self,
        directory_connector_id: str,
        *,
        actor_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        limit: int | Omit = omit,
        organization_id: Optional[str] | Omit = omit,
        page: Optional[str] | Omit = omit,
        resolution_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        status: Optional[List[BetaConnectorRequestStatus]] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncPaginator[BetaConnectorRequestRequester, AsyncPageCursor[BetaConnectorRequestRequester]]:
        """
        List the members who asked for one directory connector, one entry per request,
        newest first.

        A member who asked again after a decision has one entry per request, and only
        current members' requests are listed. The entries that one decision answered
        share its `resolution_id`, so filter by `resolution_ids[]` to list the members
        one decision answered. Returns `404` when no current member of the organization
        has asked for the connector.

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

          actor_ids: Only these members' requests (user IDs, prefixed `user_`); at most 100.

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

          resolution_ids: Only the requests these decisions answered (`resolution_id` values, prefixed
              `rsln_`); at most 100.

          status: Only requests with these statuses. Omit for all.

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
        return self._get_api_list(
            path_template(
                "/v1/organizations/connector_requests/{directory_connector_id}/requesters",
                directory_connector_id=directory_connector_id,
            ),
            page=AsyncPageCursor[BetaConnectorRequestRequester],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "actor_ids": actor_ids,
                    "limit": limit,
                    "organization_id": organization_id,
                    "page": page,
                    "resolution_ids": resolution_ids,
                    "status": status,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connector_requests.requesters.list",
                span_route="/v1/organizations/connector_requests/{directory_connector_id}/requesters",
                span_attributes={"anthropic.organization.connector_request.id": directory_connector_id},
            ),
            model=BetaConnectorRequestRequester,
        )


class RequestersWithRawResponse:
    def __init__(self, requesters: Requesters) -> None:
        self._requesters = requesters

        self.list = to_raw_response_wrapper(
            requesters.list,
        )


class AsyncRequestersWithRawResponse:
    def __init__(self, requesters: AsyncRequesters) -> None:
        self._requesters = requesters

        self.list = async_to_raw_response_wrapper(
            requesters.list,
        )


class RequestersWithStreamingResponse:
    def __init__(self, requesters: Requesters) -> None:
        self._requesters = requesters

        self.list = to_streamed_response_wrapper(
            requesters.list,
        )


class AsyncRequestersWithStreamingResponse:
    def __init__(self, requesters: AsyncRequesters) -> None:
        self._requesters = requesters

        self.list = async_to_streamed_response_wrapper(
            requesters.list,
        )
