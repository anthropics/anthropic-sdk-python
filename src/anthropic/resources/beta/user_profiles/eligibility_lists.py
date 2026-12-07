from __future__ import annotations

from typing import List
from itertools import chain

import httpx2

from ...._types import Body, Omit, Query, Headers, NotGiven, omit, not_given
from ...._utils import is_given, path_template, strip_not_given
from ...._compat import cached_property
from ...._resource import SyncAPIResource, AsyncAPIResource
from ...._response import (
    BinaryAPIResponse,
    AsyncBinaryAPIResponse,
    StreamedBinaryAPIResponse,
    AsyncStreamedBinaryAPIResponse,
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    to_custom_raw_response_wrapper,
    async_to_streamed_response_wrapper,
    to_custom_streamed_response_wrapper,
    async_to_custom_raw_response_wrapper,
    async_to_custom_streamed_response_wrapper,
)
from ....pagination import SyncPageCursor, AsyncPageCursor
from ...._base_client import AsyncPaginator, make_request_options
from ....types.anthropic_beta_param import AnthropicBetaParam
from ....types.beta.user_profiles.beta_eligibility_list import BetaEligibilityList

__all__ = ["EligibilityLists", "AsyncEligibilityLists"]


class EligibilityLists(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> EligibilityListsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return EligibilityListsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> EligibilityListsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return EligibilityListsWithStreamingResponse(self)

    def retrieve(
        self,
        eligibility_list_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        workspace_id: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaEligibilityList:
        """Read one version of an eligibility list.

        Only platforms that Anthropic has
        approved for this can call it.

        Args:
          eligibility_list_id: The ID of the version to read (`elst_...`).

          betas: This endpoint is in beta: requests must send
              `platform-efs-attestation-2026-11-05` in this header.

          workspace_id: Optional header to select the Workspace for this request. The value is a
              Workspace ID (for example, `wrkspc_011CZkZaBF1tNoB5wlCeusgy`).

              Only needed for credentials that can act on more than one Workspace. A
              credential that belongs to a specific Workspace may omit it; if sent, it must
              match that Workspace.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaEligibilityListNotFoundError:

          BetaAuthorizationCheckUnavailableError:
        """
        if not eligibility_list_id:
            raise ValueError(
                f"Expected a non-empty value for `eligibility_list_id` but received {eligibility_list_id!r}"
            )
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["platform-efs-attestation-2026-11-05"]))
                    if is_given(betas)
                    else not_given,
                    "anthropic-workspace-id": workspace_id,
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "platform-efs-attestation-2026-11-05", **(extra_headers or {})}
        return self._get(
            path_template(
                "/v1/user_profiles/eligibility_lists/{eligibility_list_id}", eligibility_list_id=eligibility_list_id
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.user_profiles.eligibility_lists.retrieve",
                span_route="/v1/user_profiles/eligibility_lists/{eligibility_list_id}",
                span_attributes={"anthropic.user_profile.eligibility_list.id": eligibility_list_id},
            ),
            cast_to=BetaEligibilityList,
        )

    def list(
        self,
        *,
        policy: str,
        limit: int | Omit = omit,
        page: str | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        workspace_id: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> SyncPageCursor[BetaEligibilityList]:
        """List the versions of the eligibility list that `policy` names, newest first.

        To
        learn whether the newest version has changed from the one you hold, send
        `limit=1` and compare the `id`. Only platforms that Anthropic has approved for
        this can call it.

        Args:
          policy: The policy attestation key that names the list. A value that names no list
              returns no versions.

          limit: The maximum number of versions to return, from 1 to 1000. Defaults to 20.

          page: The cursor for the page to return, taken from `next_page` in a previous
              response.

              Leave it out to get the first page.

          betas: This endpoint is in beta: requests must send
              `platform-efs-attestation-2026-11-05` in this header.

          workspace_id: Optional header to select the Workspace for this request. The value is a
              Workspace ID (for example, `wrkspc_011CZkZaBF1tNoB5wlCeusgy`).

              Only needed for credentials that can act on more than one Workspace. A
              credential that belongs to a specific Workspace may omit it; if sent, it must
              match that Workspace.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaAuthorizationCheckUnavailableError:
        """
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["platform-efs-attestation-2026-11-05"]))
                    if is_given(betas)
                    else not_given,
                    "anthropic-workspace-id": workspace_id,
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "platform-efs-attestation-2026-11-05", **(extra_headers or {})}
        return self._get_api_list(
            "/v1/user_profiles/eligibility_lists",
            page=SyncPageCursor[BetaEligibilityList],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "policy": policy,
                    "limit": limit,
                    "page": page,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.user_profiles.eligibility_lists.list",
                span_route="/v1/user_profiles/eligibility_lists",
            ),
            model=BetaEligibilityList,
        )

    def download(
        self,
        eligibility_list_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        workspace_id: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BinaryAPIResponse:
        """Download the file of one version of an eligibility list.

        Compare the copy's
        length and SHA-256 with the version's `file.size_bytes` and `file.sha256`, and
        download again if either differs. Only platforms that Anthropic has approved for
        this can call it.

        Args:
          eligibility_list_id: The ID of the version whose file to download (`elst_...`).

          betas: This endpoint is in beta: requests must send
              `platform-efs-attestation-2026-11-05` in this header.

          workspace_id: Optional header to select the Workspace for this request. The value is a
              Workspace ID (for example, `wrkspc_011CZkZaBF1tNoB5wlCeusgy`).

              Only needed for credentials that can act on more than one Workspace. A
              credential that belongs to a specific Workspace may omit it; if sent, it must
              match that Workspace.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaEligibilityListFileRetiredError:

          BetaEligibilityListNotFoundError:

          BetaAuthorizationCheckUnavailableError:
        """
        if not eligibility_list_id:
            raise ValueError(
                f"Expected a non-empty value for `eligibility_list_id` but received {eligibility_list_id!r}"
            )
        extra_headers = {"Accept": "application/binary", **(extra_headers or {})}
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["platform-efs-attestation-2026-11-05"]))
                    if is_given(betas)
                    else not_given,
                    "anthropic-workspace-id": workspace_id,
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "platform-efs-attestation-2026-11-05", **(extra_headers or {})}
        return self._get(
            path_template(
                "/v1/user_profiles/eligibility_lists/{eligibility_list_id}/content",
                eligibility_list_id=eligibility_list_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.user_profiles.eligibility_lists.download",
                span_route="/v1/user_profiles/eligibility_lists/{eligibility_list_id}/content",
                span_attributes={"anthropic.user_profile.eligibility_list.id": eligibility_list_id},
            ),
            cast_to=BinaryAPIResponse,
        )


class AsyncEligibilityLists(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncEligibilityListsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncEligibilityListsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncEligibilityListsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncEligibilityListsWithStreamingResponse(self)

    async def retrieve(
        self,
        eligibility_list_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        workspace_id: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaEligibilityList:
        """Read one version of an eligibility list.

        Only platforms that Anthropic has
        approved for this can call it.

        Args:
          eligibility_list_id: The ID of the version to read (`elst_...`).

          betas: This endpoint is in beta: requests must send
              `platform-efs-attestation-2026-11-05` in this header.

          workspace_id: Optional header to select the Workspace for this request. The value is a
              Workspace ID (for example, `wrkspc_011CZkZaBF1tNoB5wlCeusgy`).

              Only needed for credentials that can act on more than one Workspace. A
              credential that belongs to a specific Workspace may omit it; if sent, it must
              match that Workspace.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaEligibilityListNotFoundError:

          BetaAuthorizationCheckUnavailableError:
        """
        if not eligibility_list_id:
            raise ValueError(
                f"Expected a non-empty value for `eligibility_list_id` but received {eligibility_list_id!r}"
            )
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["platform-efs-attestation-2026-11-05"]))
                    if is_given(betas)
                    else not_given,
                    "anthropic-workspace-id": workspace_id,
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "platform-efs-attestation-2026-11-05", **(extra_headers or {})}
        return await self._get(
            path_template(
                "/v1/user_profiles/eligibility_lists/{eligibility_list_id}", eligibility_list_id=eligibility_list_id
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.user_profiles.eligibility_lists.retrieve",
                span_route="/v1/user_profiles/eligibility_lists/{eligibility_list_id}",
                span_attributes={"anthropic.user_profile.eligibility_list.id": eligibility_list_id},
            ),
            cast_to=BetaEligibilityList,
        )

    def list(
        self,
        *,
        policy: str,
        limit: int | Omit = omit,
        page: str | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        workspace_id: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncPaginator[BetaEligibilityList, AsyncPageCursor[BetaEligibilityList]]:
        """List the versions of the eligibility list that `policy` names, newest first.

        To
        learn whether the newest version has changed from the one you hold, send
        `limit=1` and compare the `id`. Only platforms that Anthropic has approved for
        this can call it.

        Args:
          policy: The policy attestation key that names the list. A value that names no list
              returns no versions.

          limit: The maximum number of versions to return, from 1 to 1000. Defaults to 20.

          page: The cursor for the page to return, taken from `next_page` in a previous
              response.

              Leave it out to get the first page.

          betas: This endpoint is in beta: requests must send
              `platform-efs-attestation-2026-11-05` in this header.

          workspace_id: Optional header to select the Workspace for this request. The value is a
              Workspace ID (for example, `wrkspc_011CZkZaBF1tNoB5wlCeusgy`).

              Only needed for credentials that can act on more than one Workspace. A
              credential that belongs to a specific Workspace may omit it; if sent, it must
              match that Workspace.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaAuthorizationCheckUnavailableError:
        """
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["platform-efs-attestation-2026-11-05"]))
                    if is_given(betas)
                    else not_given,
                    "anthropic-workspace-id": workspace_id,
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "platform-efs-attestation-2026-11-05", **(extra_headers or {})}
        return self._get_api_list(
            "/v1/user_profiles/eligibility_lists",
            page=AsyncPageCursor[BetaEligibilityList],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "policy": policy,
                    "limit": limit,
                    "page": page,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.user_profiles.eligibility_lists.list",
                span_route="/v1/user_profiles/eligibility_lists",
            ),
            model=BetaEligibilityList,
        )

    async def download(
        self,
        eligibility_list_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        workspace_id: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncBinaryAPIResponse:
        """Download the file of one version of an eligibility list.

        Compare the copy's
        length and SHA-256 with the version's `file.size_bytes` and `file.sha256`, and
        download again if either differs. Only platforms that Anthropic has approved for
        this can call it.

        Args:
          eligibility_list_id: The ID of the version whose file to download (`elst_...`).

          betas: This endpoint is in beta: requests must send
              `platform-efs-attestation-2026-11-05` in this header.

          workspace_id: Optional header to select the Workspace for this request. The value is a
              Workspace ID (for example, `wrkspc_011CZkZaBF1tNoB5wlCeusgy`).

              Only needed for credentials that can act on more than one Workspace. A
              credential that belongs to a specific Workspace may omit it; if sent, it must
              match that Workspace.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          BetaEligibilityListFileRetiredError:

          BetaEligibilityListNotFoundError:

          BetaAuthorizationCheckUnavailableError:
        """
        if not eligibility_list_id:
            raise ValueError(
                f"Expected a non-empty value for `eligibility_list_id` but received {eligibility_list_id!r}"
            )
        extra_headers = {"Accept": "application/binary", **(extra_headers or {})}
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["platform-efs-attestation-2026-11-05"]))
                    if is_given(betas)
                    else not_given,
                    "anthropic-workspace-id": workspace_id,
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "platform-efs-attestation-2026-11-05", **(extra_headers or {})}
        return await self._get(
            path_template(
                "/v1/user_profiles/eligibility_lists/{eligibility_list_id}/content",
                eligibility_list_id=eligibility_list_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={"beta": "true"},
                span_name="anthropic.user_profiles.eligibility_lists.download",
                span_route="/v1/user_profiles/eligibility_lists/{eligibility_list_id}/content",
                span_attributes={"anthropic.user_profile.eligibility_list.id": eligibility_list_id},
            ),
            cast_to=AsyncBinaryAPIResponse,
        )


class EligibilityListsWithRawResponse:
    def __init__(self, eligibility_lists: EligibilityLists) -> None:
        self._eligibility_lists = eligibility_lists

        self.retrieve = to_raw_response_wrapper(
            eligibility_lists.retrieve,
        )
        self.list = to_raw_response_wrapper(
            eligibility_lists.list,
        )
        self.download = to_custom_raw_response_wrapper(
            eligibility_lists.download,
            BinaryAPIResponse,
        )


class AsyncEligibilityListsWithRawResponse:
    def __init__(self, eligibility_lists: AsyncEligibilityLists) -> None:
        self._eligibility_lists = eligibility_lists

        self.retrieve = async_to_raw_response_wrapper(
            eligibility_lists.retrieve,
        )
        self.list = async_to_raw_response_wrapper(
            eligibility_lists.list,
        )
        self.download = async_to_custom_raw_response_wrapper(
            eligibility_lists.download,
            AsyncBinaryAPIResponse,
        )


class EligibilityListsWithStreamingResponse:
    def __init__(self, eligibility_lists: EligibilityLists) -> None:
        self._eligibility_lists = eligibility_lists

        self.retrieve = to_streamed_response_wrapper(
            eligibility_lists.retrieve,
        )
        self.list = to_streamed_response_wrapper(
            eligibility_lists.list,
        )
        self.download = to_custom_streamed_response_wrapper(
            eligibility_lists.download,
            StreamedBinaryAPIResponse,
        )


class AsyncEligibilityListsWithStreamingResponse:
    def __init__(self, eligibility_lists: AsyncEligibilityLists) -> None:
        self._eligibility_lists = eligibility_lists

        self.retrieve = async_to_streamed_response_wrapper(
            eligibility_lists.retrieve,
        )
        self.list = async_to_streamed_response_wrapper(
            eligibility_lists.list,
        )
        self.download = async_to_custom_streamed_response_wrapper(
            eligibility_lists.download,
            AsyncStreamedBinaryAPIResponse,
        )
