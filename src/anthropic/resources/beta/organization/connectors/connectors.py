from __future__ import annotations

from typing import List, Union, Optional
from datetime import datetime
from itertools import chain
from typing_extensions import Literal

import httpx2

from ....._types import Body, Omit, Query, Headers, NotGiven, SequenceNotStr, omit, not_given
from ....._utils import is_given, path_template, strip_not_given
from .rbac_roles import (
    RBACRoles,
    AsyncRBACRoles,
    RBACRolesWithRawResponse,
    AsyncRBACRolesWithRawResponse,
    RBACRolesWithStreamingResponse,
    AsyncRBACRolesWithStreamingResponse,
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
from .....types.beta.organization.beta_connector import BetaConnector

__all__ = ["Connectors", "AsyncConnectors"]


class Connectors(SyncAPIResource):
    @cached_property
    def rbac_roles(self) -> RBACRoles:
        return RBACRoles(self._client)

    @cached_property
    def with_raw_response(self) -> ConnectorsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return ConnectorsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> ConnectorsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return ConnectorsWithStreamingResponse(self)

    def retrieve(
        self,
        connector_id: str,
        *,
        organization_id: Optional[str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaConnector:
        """
        Retrieve one of the organization's Connectors by ID.

        A connector the organization has removed returns `404`.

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
          connector_id: ID of the Connector (prefixed `mcpsrv_`).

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
        """
        if not connector_id:
            raise ValueError(f"Expected a non-empty value for `connector_id` but received {connector_id!r}")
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
            path_template("/v1/organizations/connectors/{connector_id}", connector_id=connector_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={"organization_id": organization_id},
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connectors.retrieve",
                span_route="/v1/organizations/connectors/{connector_id}",
                span_attributes={"anthropic.organization.connector.id": connector_id},
            ),
            cast_to=BetaConnector,
        )

    def list(
        self,
        *,
        created_at_gt: Union[str, datetime, None] | Omit = omit,
        created_at_gte: Union[str, datetime, None] | Omit = omit,
        created_at_lt: Union[str, datetime, None] | Omit = omit,
        created_at_lte: Union[str, datetime, None] | Omit = omit,
        directory_connector_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        enabled: Optional[bool] | Omit = omit,
        installation_source: Optional[Literal["custom", "directory"]] | Omit = omit,
        limit: int | Omit = omit,
        organization_id: Optional[str] | Omit = omit,
        page: Optional[str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> SyncPageCursor[BetaConnector]:
        """
        List the organization's Connectors, the most recently added first.

        A Connector is a remote MCP server the organization has added for its members:
        from the connector directory in claude.ai, as a custom connector by URL, by
        approving a Connector Request, or added by Anthropic (see `created_by`). A
        removed connector is not listed. `enabled` is the owner's on/off switch, and
        `tool_policies` are the most the owner lets members allow for each tool, with
        `*` as the connector-wide default. What each RBAC Role grants for a connector is
        on the List Connector RBAC Roles endpoint.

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
          created_at_gt: RFC 3339 timestamp bound; combine [gte], [gt], [lte], [lt].

          created_at_gte: RFC 3339 timestamp bound; combine [gte], [gt], [lte], [lt].

          created_at_lt: RFC 3339 timestamp bound; combine [gte], [gt], [lte], [lt].

          created_at_lte: RFC 3339 timestamp bound; combine [gte], [gt], [lte], [lt].

          directory_connector_ids: Only connectors added from these directory listings (prefixed `mcpd_`); at
              most 100.

          enabled: Only connectors whose `enabled` switch has this value.

          installation_source: Only connectors added this way: `directory` or `custom`.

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

          betas: This endpoint is in beta: requests must send `ce-connectors-2026-09-16` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaTooManyConnectorsError:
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
            "/v1/organizations/connectors",
            page=SyncPageCursor[BetaConnector],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "created_at[gt]": created_at_gt,
                    "created_at[gte]": created_at_gte,
                    "created_at[lt]": created_at_lt,
                    "created_at[lte]": created_at_lte,
                    "directory_connector_ids": directory_connector_ids,
                    "enabled": enabled,
                    "installation_source": installation_source,
                    "limit": limit,
                    "organization_id": organization_id,
                    "page": page,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connectors.list",
                span_route="/v1/organizations/connectors",
            ),
            model=BetaConnector,
        )


class AsyncConnectors(AsyncAPIResource):
    @cached_property
    def rbac_roles(self) -> AsyncRBACRoles:
        return AsyncRBACRoles(self._client)

    @cached_property
    def with_raw_response(self) -> AsyncConnectorsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncConnectorsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncConnectorsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncConnectorsWithStreamingResponse(self)

    async def retrieve(
        self,
        connector_id: str,
        *,
        organization_id: Optional[str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaConnector:
        """
        Retrieve one of the organization's Connectors by ID.

        A connector the organization has removed returns `404`.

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
          connector_id: ID of the Connector (prefixed `mcpsrv_`).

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
        """
        if not connector_id:
            raise ValueError(f"Expected a non-empty value for `connector_id` but received {connector_id!r}")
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
            path_template("/v1/organizations/connectors/{connector_id}", connector_id=connector_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={"organization_id": organization_id},
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connectors.retrieve",
                span_route="/v1/organizations/connectors/{connector_id}",
                span_attributes={"anthropic.organization.connector.id": connector_id},
            ),
            cast_to=BetaConnector,
        )

    def list(
        self,
        *,
        created_at_gt: Union[str, datetime, None] | Omit = omit,
        created_at_gte: Union[str, datetime, None] | Omit = omit,
        created_at_lt: Union[str, datetime, None] | Omit = omit,
        created_at_lte: Union[str, datetime, None] | Omit = omit,
        directory_connector_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        enabled: Optional[bool] | Omit = omit,
        installation_source: Optional[Literal["custom", "directory"]] | Omit = omit,
        limit: int | Omit = omit,
        organization_id: Optional[str] | Omit = omit,
        page: Optional[str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncPaginator[BetaConnector, AsyncPageCursor[BetaConnector]]:
        """
        List the organization's Connectors, the most recently added first.

        A Connector is a remote MCP server the organization has added for its members:
        from the connector directory in claude.ai, as a custom connector by URL, by
        approving a Connector Request, or added by Anthropic (see `created_by`). A
        removed connector is not listed. `enabled` is the owner's on/off switch, and
        `tool_policies` are the most the owner lets members allow for each tool, with
        `*` as the connector-wide default. What each RBAC Role grants for a connector is
        on the List Connector RBAC Roles endpoint.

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
          created_at_gt: RFC 3339 timestamp bound; combine [gte], [gt], [lte], [lt].

          created_at_gte: RFC 3339 timestamp bound; combine [gte], [gt], [lte], [lt].

          created_at_lt: RFC 3339 timestamp bound; combine [gte], [gt], [lte], [lt].

          created_at_lte: RFC 3339 timestamp bound; combine [gte], [gt], [lte], [lt].

          directory_connector_ids: Only connectors added from these directory listings (prefixed `mcpd_`); at
              most 100.

          enabled: Only connectors whose `enabled` switch has this value.

          installation_source: Only connectors added this way: `directory` or `custom`.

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

          betas: This endpoint is in beta: requests must send `ce-connectors-2026-09-16` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaTooManyConnectorsError:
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
            "/v1/organizations/connectors",
            page=AsyncPageCursor[BetaConnector],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "created_at[gt]": created_at_gt,
                    "created_at[gte]": created_at_gte,
                    "created_at[lt]": created_at_lt,
                    "created_at[lte]": created_at_lte,
                    "directory_connector_ids": directory_connector_ids,
                    "enabled": enabled,
                    "installation_source": installation_source,
                    "limit": limit,
                    "organization_id": organization_id,
                    "page": page,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connectors.list",
                span_route="/v1/organizations/connectors",
            ),
            model=BetaConnector,
        )


class ConnectorsWithRawResponse:
    def __init__(self, connectors: Connectors) -> None:
        self._connectors = connectors

        self.retrieve = to_raw_response_wrapper(
            connectors.retrieve,
        )
        self.list = to_raw_response_wrapper(
            connectors.list,
        )

    @cached_property
    def rbac_roles(self) -> RBACRolesWithRawResponse:
        return RBACRolesWithRawResponse(self._connectors.rbac_roles)


class AsyncConnectorsWithRawResponse:
    def __init__(self, connectors: AsyncConnectors) -> None:
        self._connectors = connectors

        self.retrieve = async_to_raw_response_wrapper(
            connectors.retrieve,
        )
        self.list = async_to_raw_response_wrapper(
            connectors.list,
        )

    @cached_property
    def rbac_roles(self) -> AsyncRBACRolesWithRawResponse:
        return AsyncRBACRolesWithRawResponse(self._connectors.rbac_roles)


class ConnectorsWithStreamingResponse:
    def __init__(self, connectors: Connectors) -> None:
        self._connectors = connectors

        self.retrieve = to_streamed_response_wrapper(
            connectors.retrieve,
        )
        self.list = to_streamed_response_wrapper(
            connectors.list,
        )

    @cached_property
    def rbac_roles(self) -> RBACRolesWithStreamingResponse:
        return RBACRolesWithStreamingResponse(self._connectors.rbac_roles)


class AsyncConnectorsWithStreamingResponse:
    def __init__(self, connectors: AsyncConnectors) -> None:
        self._connectors = connectors

        self.retrieve = async_to_streamed_response_wrapper(
            connectors.retrieve,
        )
        self.list = async_to_streamed_response_wrapper(
            connectors.list,
        )

    @cached_property
    def rbac_roles(self) -> AsyncRBACRolesWithStreamingResponse:
        return AsyncRBACRolesWithStreamingResponse(self._connectors.rbac_roles)
