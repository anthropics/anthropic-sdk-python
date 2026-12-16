from __future__ import annotations

from typing import List, Optional
from itertools import chain

import httpx2

from ....._types import Body, Omit, Query, Headers, NotGiven, omit, not_given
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
from .....types.beta.organization.connectors.beta_connector_rbac_role import BetaConnectorRBACRole

__all__ = ["RBACRoles", "AsyncRBACRoles"]


class RBACRoles(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> RBACRolesWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return RBACRolesWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> RBACRolesWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return RBACRolesWithStreamingResponse(self)

    def list(
        self,
        connector_id: str,
        *,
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
    ) -> SyncPageCursor[BetaConnectorRBACRole]:
        """
        List what each of the organization's RBAC Roles grants for one Connector.

        There is one entry per RBAC Role the organization has, whether or not the role
        grants the connector, in the order the List RBAC Roles endpoint returns the
        roles. RBAC Roles limit only members whose organization role is `managed`. Such
        a member may use the connector when any RBAC Role they hold grants it, and the
        Connector's `enabled` switch and `tool_policies` still apply. An organization
        with no RBAC Roles gets an empty list. Read a role's `display_name` with the Get
        RBAC Role endpoint, which needs its own scopes.

        An entry's `permission` is `unknown` when this endpoint did not determine that
        role's access, because the role holds more permissions than this endpoint reads
        or was no longer found when its permissions were read. Do not read `unknown` as
        `blocked`. Read the page again, and if the value persists, list that role's
        permissions with the List RBAC Role Permissions endpoint, which needs one of its
        own scopes, such as `read:org_audit`.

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
        return self._get_api_list(
            path_template("/v1/organizations/connectors/{connector_id}/rbac_roles", connector_id=connector_id),
            page=SyncPageCursor[BetaConnectorRBACRole],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "limit": limit,
                    "organization_id": organization_id,
                    "page": page,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connectors.rbac_roles.list",
                span_route="/v1/organizations/connectors/{connector_id}/rbac_roles",
                span_attributes={"anthropic.organization.connector.id": connector_id},
            ),
            model=BetaConnectorRBACRole,
        )


class AsyncRBACRoles(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncRBACRolesWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncRBACRolesWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncRBACRolesWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncRBACRolesWithStreamingResponse(self)

    def list(
        self,
        connector_id: str,
        *,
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
    ) -> AsyncPaginator[BetaConnectorRBACRole, AsyncPageCursor[BetaConnectorRBACRole]]:
        """
        List what each of the organization's RBAC Roles grants for one Connector.

        There is one entry per RBAC Role the organization has, whether or not the role
        grants the connector, in the order the List RBAC Roles endpoint returns the
        roles. RBAC Roles limit only members whose organization role is `managed`. Such
        a member may use the connector when any RBAC Role they hold grants it, and the
        Connector's `enabled` switch and `tool_policies` still apply. An organization
        with no RBAC Roles gets an empty list. Read a role's `display_name` with the Get
        RBAC Role endpoint, which needs its own scopes.

        An entry's `permission` is `unknown` when this endpoint did not determine that
        role's access, because the role holds more permissions than this endpoint reads
        or was no longer found when its permissions were read. Do not read `unknown` as
        `blocked`. Read the page again, and if the value persists, list that role's
        permissions with the List RBAC Role Permissions endpoint, which needs one of its
        own scopes, such as `read:org_audit`.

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
        return self._get_api_list(
            path_template("/v1/organizations/connectors/{connector_id}/rbac_roles", connector_id=connector_id),
            page=AsyncPageCursor[BetaConnectorRBACRole],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "limit": limit,
                    "organization_id": organization_id,
                    "page": page,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connectors.rbac_roles.list",
                span_route="/v1/organizations/connectors/{connector_id}/rbac_roles",
                span_attributes={"anthropic.organization.connector.id": connector_id},
            ),
            model=BetaConnectorRBACRole,
        )


class RBACRolesWithRawResponse:
    def __init__(self, rbac_roles: RBACRoles) -> None:
        self._rbac_roles = rbac_roles

        self.list = to_raw_response_wrapper(
            rbac_roles.list,
        )


class AsyncRBACRolesWithRawResponse:
    def __init__(self, rbac_roles: AsyncRBACRoles) -> None:
        self._rbac_roles = rbac_roles

        self.list = async_to_raw_response_wrapper(
            rbac_roles.list,
        )


class RBACRolesWithStreamingResponse:
    def __init__(self, rbac_roles: RBACRoles) -> None:
        self._rbac_roles = rbac_roles

        self.list = to_streamed_response_wrapper(
            rbac_roles.list,
        )


class AsyncRBACRolesWithStreamingResponse:
    def __init__(self, rbac_roles: AsyncRBACRoles) -> None:
        self._rbac_roles = rbac_roles

        self.list = async_to_streamed_response_wrapper(
            rbac_roles.list,
        )
