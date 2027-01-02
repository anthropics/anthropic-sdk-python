from __future__ import annotations

from typing import List, Optional
from itertools import chain

import httpx2

from ...._types import Body, Omit, Query, Headers, NotGiven, omit, not_given
from ...._utils import is_given, path_template, strip_not_given
from ...._compat import cached_property
from ...._resource import SyncAPIResource, AsyncAPIResource
from ...._response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from ....pagination import SyncPageCursor, AsyncPageCursor
from ...._base_client import AsyncPaginator, make_request_options
from ....types.anthropic_beta_param import AnthropicBetaParam
from ....types.beta.organization.beta_connector_request_block import BetaConnectorRequestBlock
from ....types.beta.organization.beta_deleted_connector_request_block import BetaDeletedConnectorRequestBlock

__all__ = ["ConnectorRequestBlocks", "AsyncConnectorRequestBlocks"]


class ConnectorRequestBlocks(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> ConnectorRequestBlocksWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return ConnectorRequestBlocksWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> ConnectorRequestBlocksWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return ConnectorRequestBlocksWithStreamingResponse(self)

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
    ) -> BetaConnectorRequestBlock:
        """
        Retrieve the organization's Connector Request Block for one directory connector.

        Returns `404` when the connector is not blocked.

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
                "/v1/organizations/connector_request_blocks/{directory_connector_id}",
                directory_connector_id=directory_connector_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={"organization_id": organization_id},
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connector_request_blocks.retrieve",
                span_route="/v1/organizations/connector_request_blocks/{directory_connector_id}",
                span_attributes={"anthropic.organization.connector_request_block.id": directory_connector_id},
            ),
            cast_to=BetaConnectorRequestBlock,
        )

    def list(
        self,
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
    ) -> SyncPageCursor[BetaConnectorRequestBlock]:
        """
        List the organization's Connector Request Blocks, the most recently set first.

        A Connector Request Block stops the organization's members from asking for one
        directory connector in claude.ai. It is identified by `directory_connector.id`
        and has no ID of its own. A block is set with the Set Connector Request Block
        endpoint, by denying a Connector Request with `block`, or by an owner who
        declines the connector with a block in claude.ai, and it does not expire. It is
        removed with the Delete Connector Request Block endpoint, by approving the
        connector's Connector Request, or when an owner enables the connector in
        claude.ai. A block can exist for a connector that nobody asked for, and is
        independent of a Connector Request's `status`.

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
          limit: Page size; default 20, max 1000.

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
            "/v1/organizations/connector_request_blocks",
            page=SyncPageCursor[BetaConnectorRequestBlock],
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
                span_name="anthropic.organization.connector_request_blocks.list",
                span_route="/v1/organizations/connector_request_blocks",
            ),
            model=BetaConnectorRequestBlock,
        )

    def delete(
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
    ) -> BetaDeletedConnectorRequestBlock:
        """
        Remove the organization's Connector Request Block for one directory connector,
        so that members can ask for the connector again.

        Nothing else changes: members waiting on the connector keep waiting, and the
        connector is not enabled. Returns `404` when the connector is not blocked,
        including when its block was already removed.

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
          SandboxEgressRestrictedError:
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
        return self._delete(
            path_template(
                "/v1/organizations/connector_request_blocks/{directory_connector_id}",
                directory_connector_id=directory_connector_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connector_request_blocks.delete",
                span_route="/v1/organizations/connector_request_blocks/{directory_connector_id}",
                span_attributes={"anthropic.organization.connector_request_block.id": directory_connector_id},
            ),
            cast_to=BetaDeletedConnectorRequestBlock,
        )

    def set(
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
    ) -> BetaConnectorRequestBlock:
        """
        Block one directory connector for the organization, whether or not any member
        asked for it.

        Members can no longer ask for the connector, and every member waiting on it is
        denied, as the Deny Connector Request endpoint does. The block is set whatever
        the Connector Request's `status`. A block that is already present is left as it
        is and returned. Only a connector that the connector directory lists and shows
        to the organization can be blocked with this endpoint, and any other returns
        `404`. To block one that it no longer shows, deny its Connector Request with
        `block`. A block on a connector that the organization has enabled takes effect
        once the connector is removed.

        Setting a block is done in steps that each take effect on their own. A `503`
        means the call may have stopped part of the way: members it denied stay denied,
        no block was recorded, and repeating the call finishes it. A `503` with error
        code `block_not_recorded` means that every waiting member was denied but the
        block was not recorded. Repeat the call to finish. If the directory has stopped
        showing the connector meanwhile, the repeat returns `404`, and denying its
        Connector Request with `block` sets the block instead.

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
                "/v1/organizations/connector_request_blocks/{directory_connector_id}",
                directory_connector_id=directory_connector_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connector_request_blocks.set",
                span_route="/v1/organizations/connector_request_blocks/{directory_connector_id}",
                span_attributes={"anthropic.organization.connector_request_block.id": directory_connector_id},
            ),
            cast_to=BetaConnectorRequestBlock,
        )


class AsyncConnectorRequestBlocks(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncConnectorRequestBlocksWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncConnectorRequestBlocksWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncConnectorRequestBlocksWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncConnectorRequestBlocksWithStreamingResponse(self)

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
    ) -> BetaConnectorRequestBlock:
        """
        Retrieve the organization's Connector Request Block for one directory connector.

        Returns `404` when the connector is not blocked.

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
                "/v1/organizations/connector_request_blocks/{directory_connector_id}",
                directory_connector_id=directory_connector_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={"organization_id": organization_id},
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connector_request_blocks.retrieve",
                span_route="/v1/organizations/connector_request_blocks/{directory_connector_id}",
                span_attributes={"anthropic.organization.connector_request_block.id": directory_connector_id},
            ),
            cast_to=BetaConnectorRequestBlock,
        )

    def list(
        self,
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
    ) -> AsyncPaginator[BetaConnectorRequestBlock, AsyncPageCursor[BetaConnectorRequestBlock]]:
        """
        List the organization's Connector Request Blocks, the most recently set first.

        A Connector Request Block stops the organization's members from asking for one
        directory connector in claude.ai. It is identified by `directory_connector.id`
        and has no ID of its own. A block is set with the Set Connector Request Block
        endpoint, by denying a Connector Request with `block`, or by an owner who
        declines the connector with a block in claude.ai, and it does not expire. It is
        removed with the Delete Connector Request Block endpoint, by approving the
        connector's Connector Request, or when an owner enables the connector in
        claude.ai. A block can exist for a connector that nobody asked for, and is
        independent of a Connector Request's `status`.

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
          limit: Page size; default 20, max 1000.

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
            "/v1/organizations/connector_request_blocks",
            page=AsyncPageCursor[BetaConnectorRequestBlock],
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
                span_name="anthropic.organization.connector_request_blocks.list",
                span_route="/v1/organizations/connector_request_blocks",
            ),
            model=BetaConnectorRequestBlock,
        )

    async def delete(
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
    ) -> BetaDeletedConnectorRequestBlock:
        """
        Remove the organization's Connector Request Block for one directory connector,
        so that members can ask for the connector again.

        Nothing else changes: members waiting on the connector keep waiting, and the
        connector is not enabled. Returns `404` when the connector is not blocked,
        including when its block was already removed.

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
          SandboxEgressRestrictedError:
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
        return await self._delete(
            path_template(
                "/v1/organizations/connector_request_blocks/{directory_connector_id}",
                directory_connector_id=directory_connector_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connector_request_blocks.delete",
                span_route="/v1/organizations/connector_request_blocks/{directory_connector_id}",
                span_attributes={"anthropic.organization.connector_request_block.id": directory_connector_id},
            ),
            cast_to=BetaDeletedConnectorRequestBlock,
        )

    async def set(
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
    ) -> BetaConnectorRequestBlock:
        """
        Block one directory connector for the organization, whether or not any member
        asked for it.

        Members can no longer ask for the connector, and every member waiting on it is
        denied, as the Deny Connector Request endpoint does. The block is set whatever
        the Connector Request's `status`. A block that is already present is left as it
        is and returned. Only a connector that the connector directory lists and shows
        to the organization can be blocked with this endpoint, and any other returns
        `404`. To block one that it no longer shows, deny its Connector Request with
        `block`. A block on a connector that the organization has enabled takes effect
        once the connector is removed.

        Setting a block is done in steps that each take effect on their own. A `503`
        means the call may have stopped part of the way: members it denied stay denied,
        no block was recorded, and repeating the call finishes it. A `503` with error
        code `block_not_recorded` means that every waiting member was denied but the
        block was not recorded. Repeat the call to finish. If the directory has stopped
        showing the connector meanwhile, the repeat returns `404`, and denying its
        Connector Request with `block` sets the block instead.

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
                "/v1/organizations/connector_request_blocks/{directory_connector_id}",
                directory_connector_id=directory_connector_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.connector_request_blocks.set",
                span_route="/v1/organizations/connector_request_blocks/{directory_connector_id}",
                span_attributes={"anthropic.organization.connector_request_block.id": directory_connector_id},
            ),
            cast_to=BetaConnectorRequestBlock,
        )


class ConnectorRequestBlocksWithRawResponse:
    def __init__(self, connector_request_blocks: ConnectorRequestBlocks) -> None:
        self._connector_request_blocks = connector_request_blocks

        self.retrieve = to_raw_response_wrapper(
            connector_request_blocks.retrieve,
        )
        self.list = to_raw_response_wrapper(
            connector_request_blocks.list,
        )
        self.delete = to_raw_response_wrapper(
            connector_request_blocks.delete,
        )
        self.set = to_raw_response_wrapper(
            connector_request_blocks.set,
        )


class AsyncConnectorRequestBlocksWithRawResponse:
    def __init__(self, connector_request_blocks: AsyncConnectorRequestBlocks) -> None:
        self._connector_request_blocks = connector_request_blocks

        self.retrieve = async_to_raw_response_wrapper(
            connector_request_blocks.retrieve,
        )
        self.list = async_to_raw_response_wrapper(
            connector_request_blocks.list,
        )
        self.delete = async_to_raw_response_wrapper(
            connector_request_blocks.delete,
        )
        self.set = async_to_raw_response_wrapper(
            connector_request_blocks.set,
        )


class ConnectorRequestBlocksWithStreamingResponse:
    def __init__(self, connector_request_blocks: ConnectorRequestBlocks) -> None:
        self._connector_request_blocks = connector_request_blocks

        self.retrieve = to_streamed_response_wrapper(
            connector_request_blocks.retrieve,
        )
        self.list = to_streamed_response_wrapper(
            connector_request_blocks.list,
        )
        self.delete = to_streamed_response_wrapper(
            connector_request_blocks.delete,
        )
        self.set = to_streamed_response_wrapper(
            connector_request_blocks.set,
        )


class AsyncConnectorRequestBlocksWithStreamingResponse:
    def __init__(self, connector_request_blocks: AsyncConnectorRequestBlocks) -> None:
        self._connector_request_blocks = connector_request_blocks

        self.retrieve = async_to_streamed_response_wrapper(
            connector_request_blocks.retrieve,
        )
        self.list = async_to_streamed_response_wrapper(
            connector_request_blocks.list,
        )
        self.delete = async_to_streamed_response_wrapper(
            connector_request_blocks.delete,
        )
        self.set = async_to_streamed_response_wrapper(
            connector_request_blocks.set,
        )
