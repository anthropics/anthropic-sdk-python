from __future__ import annotations

from typing import List
from itertools import chain

import httpx2

from ...._types import Body, Omit, Query, Headers, NotGiven, SequenceNotStr, omit, not_given
from ...._utils import is_given, strip_not_given
from ...._compat import cached_property
from ...._resource import SyncAPIResource, AsyncAPIResource
from ...._response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from ...._base_client import make_request_options
from ....types.anthropic_beta_param import AnthropicBetaParam
from ....types.beta.organization.beta_ip_allowlist import BetaIPAllowlist

__all__ = ["IPAllowlist", "AsyncIPAllowlist"]


class IPAllowlist(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> IPAllowlistWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return IPAllowlistWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> IPAllowlistWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return IPAllowlistWithStreamingResponse(self)

    def retrieve(
        self,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaIPAllowlist:
        """
        Retrieve the organization's IP allowlist and whether it is enforced.

        **Accepted credentials:** in a Claude Enterprise organization, an
        organization-level Admin API key with the `read:ip_allowlist`,
        `write:ip_allowlist` or `read:org_audit` scope. In a Claude Console
        organization, an Admin API key, an OAuth access token with the `org:admin`
        scope, or a personal key or service account key that isn't scoped to a workspace
        and whose linked account has the admin role.

        While the list is enforced and holds a range, a request from an address outside
        it returns `403`.

        Every request must include the beta header
        `anthropic-beta: admin-ip-allowlist-2026-10-22`. A request without it, or from
        an organization not enabled for this beta, returns `404`. The IP Allowlist API
        is in beta and is available to Claude Enterprise and Claude Console
        organizations. It is not available to organizations managed through a cloud
        provider.

        Args:
          betas: This endpoint is in beta: requests must send `admin-ip-allowlist-2026-10-22` in
              this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          OrganizationTypeNotSupportedError:

          BetaIPNotInAllowedRangeError:

          SandboxEgressRestrictedError:
        """
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["admin-ip-allowlist-2026-10-22"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "admin-ip-allowlist-2026-10-22", **(extra_headers or {})}
        return self._get(
            "/v1/organizations/ip_allowlist",
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.ip_allowlist.retrieve",
                span_route="/v1/organizations/ip_allowlist",
            ),
            cast_to=BetaIPAllowlist,
        )

    def update(
        self,
        *,
        ip_ranges: SequenceNotStr[str],
        ip_ranges_version: str,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaIPAllowlist:
        """
        Replace the organization's IP allowlist with a new list, in one atomic write.
        Ranges the request leaves out are removed. This does not turn enforcement on or
        off.

        Send the `ip_ranges_version` from the read the change is based on. If the list
        has changed since then and the request would change it, the request returns
        `409` with the error code `ip_allowlist_version_mismatch`: read the list again,
        reapply your change to it, and send the new version.

        While the list is enforced, it cannot be empty and must include the address the
        request comes from. Only that address is checked, so a replace can shut out your
        other systems. A change normally applies within about 15 minutes and can take
        longer. Until then, a removed range can still be accepted and an added one
        refused, so wait before you move traffic to a new range.

        A request cannot grow the list past 1,000 ranges, and a new range can be no
        broader than `/8` in IPv4 or `/32` in IPv6. One request can add and remove up to
        450 ranges in total, so make a larger change over several requests.

        An SDK can retry a request by itself, so an error can follow an attempt that
        applied. Wait a few seconds and read the list before you retry.

        **Accepted credentials:** in a Claude Enterprise organization, an
        organization-level Admin API key with the `write:ip_allowlist` scope. In a
        Claude Console organization, an Admin API key, an OAuth access token with the
        `org:admin` scope, or a personal key or service account key that isn't scoped to
        a workspace and whose linked account has the admin role.

        While the list is enforced and holds a range, a request from an address outside
        it returns `403`.

        Every request must include the beta header
        `anthropic-beta: admin-ip-allowlist-2026-10-22`. A request without it, or from
        an organization not enabled for this beta, returns `404`. The IP Allowlist API
        is in beta and is available to Claude Enterprise and Claude Console
        organizations. It is not available to organizations managed through a cloud
        provider.

        Args:
          ip_ranges: Every range the list should hold, each an IPv4 or IPv6 range in CIDR notation or
              a single address. The response returns each range in a normalized form, so
              `10.0.0.5/24` becomes `10.0.0.0/24`.

          ip_ranges_version: The `ip_ranges_version` from the read or replace this change is based on.

          betas: This endpoint is in beta: requests must send `admin-ip-allowlist-2026-10-22` in
              this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaIPAllowlistCannotRemoveLastRangeError:

          BetaIPAllowlistDuplicateRangeError:

          BetaIPAllowlistRangeTooBroadError:

          BetaIPAllowlistTooManyChangesError:

          BetaIPAllowlistTooManyRangesError:

          BetaIPAllowlistWouldLockOutError:

          OrganizationTypeNotSupportedError:

          BetaIPAllowlistChangesDisabledError:

          BetaIPNotInAllowedRangeError:

          SandboxEgressRestrictedError:

          BetaIPAllowlistBusyError:

          BetaIPAllowlistVersionMismatchError:
        """
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["admin-ip-allowlist-2026-10-22"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "admin-ip-allowlist-2026-10-22", **(extra_headers or {})}
        return self._post(
            "/v1/organizations/ip_allowlist",
            body={
                "ip_ranges": ip_ranges,
                "ip_ranges_version": ip_ranges_version,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.ip_allowlist.update",
                span_route="/v1/organizations/ip_allowlist",
            ),
            cast_to=BetaIPAllowlist,
        )


class AsyncIPAllowlist(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncIPAllowlistWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncIPAllowlistWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncIPAllowlistWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncIPAllowlistWithStreamingResponse(self)

    async def retrieve(
        self,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaIPAllowlist:
        """
        Retrieve the organization's IP allowlist and whether it is enforced.

        **Accepted credentials:** in a Claude Enterprise organization, an
        organization-level Admin API key with the `read:ip_allowlist`,
        `write:ip_allowlist` or `read:org_audit` scope. In a Claude Console
        organization, an Admin API key, an OAuth access token with the `org:admin`
        scope, or a personal key or service account key that isn't scoped to a workspace
        and whose linked account has the admin role.

        While the list is enforced and holds a range, a request from an address outside
        it returns `403`.

        Every request must include the beta header
        `anthropic-beta: admin-ip-allowlist-2026-10-22`. A request without it, or from
        an organization not enabled for this beta, returns `404`. The IP Allowlist API
        is in beta and is available to Claude Enterprise and Claude Console
        organizations. It is not available to organizations managed through a cloud
        provider.

        Args:
          betas: This endpoint is in beta: requests must send `admin-ip-allowlist-2026-10-22` in
              this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          OrganizationTypeNotSupportedError:

          BetaIPNotInAllowedRangeError:

          SandboxEgressRestrictedError:
        """
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["admin-ip-allowlist-2026-10-22"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "admin-ip-allowlist-2026-10-22", **(extra_headers or {})}
        return await self._get(
            "/v1/organizations/ip_allowlist",
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.ip_allowlist.retrieve",
                span_route="/v1/organizations/ip_allowlist",
            ),
            cast_to=BetaIPAllowlist,
        )

    async def update(
        self,
        *,
        ip_ranges: SequenceNotStr[str],
        ip_ranges_version: str,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaIPAllowlist:
        """
        Replace the organization's IP allowlist with a new list, in one atomic write.
        Ranges the request leaves out are removed. This does not turn enforcement on or
        off.

        Send the `ip_ranges_version` from the read the change is based on. If the list
        has changed since then and the request would change it, the request returns
        `409` with the error code `ip_allowlist_version_mismatch`: read the list again,
        reapply your change to it, and send the new version.

        While the list is enforced, it cannot be empty and must include the address the
        request comes from. Only that address is checked, so a replace can shut out your
        other systems. A change normally applies within about 15 minutes and can take
        longer. Until then, a removed range can still be accepted and an added one
        refused, so wait before you move traffic to a new range.

        A request cannot grow the list past 1,000 ranges, and a new range can be no
        broader than `/8` in IPv4 or `/32` in IPv6. One request can add and remove up to
        450 ranges in total, so make a larger change over several requests.

        An SDK can retry a request by itself, so an error can follow an attempt that
        applied. Wait a few seconds and read the list before you retry.

        **Accepted credentials:** in a Claude Enterprise organization, an
        organization-level Admin API key with the `write:ip_allowlist` scope. In a
        Claude Console organization, an Admin API key, an OAuth access token with the
        `org:admin` scope, or a personal key or service account key that isn't scoped to
        a workspace and whose linked account has the admin role.

        While the list is enforced and holds a range, a request from an address outside
        it returns `403`.

        Every request must include the beta header
        `anthropic-beta: admin-ip-allowlist-2026-10-22`. A request without it, or from
        an organization not enabled for this beta, returns `404`. The IP Allowlist API
        is in beta and is available to Claude Enterprise and Claude Console
        organizations. It is not available to organizations managed through a cloud
        provider.

        Args:
          ip_ranges: Every range the list should hold, each an IPv4 or IPv6 range in CIDR notation or
              a single address. The response returns each range in a normalized form, so
              `10.0.0.5/24` becomes `10.0.0.0/24`.

          ip_ranges_version: The `ip_ranges_version` from the read or replace this change is based on.

          betas: This endpoint is in beta: requests must send `admin-ip-allowlist-2026-10-22` in
              this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaIPAllowlistCannotRemoveLastRangeError:

          BetaIPAllowlistDuplicateRangeError:

          BetaIPAllowlistRangeTooBroadError:

          BetaIPAllowlistTooManyChangesError:

          BetaIPAllowlistTooManyRangesError:

          BetaIPAllowlistWouldLockOutError:

          OrganizationTypeNotSupportedError:

          BetaIPAllowlistChangesDisabledError:

          BetaIPNotInAllowedRangeError:

          SandboxEgressRestrictedError:

          BetaIPAllowlistBusyError:

          BetaIPAllowlistVersionMismatchError:
        """
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["admin-ip-allowlist-2026-10-22"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "admin-ip-allowlist-2026-10-22", **(extra_headers or {})}
        return await self._post(
            "/v1/organizations/ip_allowlist",
            body={
                "ip_ranges": ip_ranges,
                "ip_ranges_version": ip_ranges_version,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.ip_allowlist.update",
                span_route="/v1/organizations/ip_allowlist",
            ),
            cast_to=BetaIPAllowlist,
        )


class IPAllowlistWithRawResponse:
    def __init__(self, ip_allowlist: IPAllowlist) -> None:
        self._ip_allowlist = ip_allowlist

        self.retrieve = to_raw_response_wrapper(
            ip_allowlist.retrieve,
        )
        self.update = to_raw_response_wrapper(
            ip_allowlist.update,
        )


class AsyncIPAllowlistWithRawResponse:
    def __init__(self, ip_allowlist: AsyncIPAllowlist) -> None:
        self._ip_allowlist = ip_allowlist

        self.retrieve = async_to_raw_response_wrapper(
            ip_allowlist.retrieve,
        )
        self.update = async_to_raw_response_wrapper(
            ip_allowlist.update,
        )


class IPAllowlistWithStreamingResponse:
    def __init__(self, ip_allowlist: IPAllowlist) -> None:
        self._ip_allowlist = ip_allowlist

        self.retrieve = to_streamed_response_wrapper(
            ip_allowlist.retrieve,
        )
        self.update = to_streamed_response_wrapper(
            ip_allowlist.update,
        )


class AsyncIPAllowlistWithStreamingResponse:
    def __init__(self, ip_allowlist: AsyncIPAllowlist) -> None:
        self._ip_allowlist = ip_allowlist

        self.retrieve = async_to_streamed_response_wrapper(
            ip_allowlist.retrieve,
        )
        self.update = async_to_streamed_response_wrapper(
            ip_allowlist.update,
        )
