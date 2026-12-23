from __future__ import annotations

from typing import List, Union, Optional
from datetime import datetime
from typing_extensions import Literal

import httpx2

from ....._types import Body, Omit, Query, Headers, NotGiven, omit, not_given
from ....._utils import is_given, strip_not_given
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
from .....types.beta.organization.academy.beta_academy_enrollment import BetaAcademyEnrollment

__all__ = ["Enrollments", "AsyncEnrollments"]


class Enrollments(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> EnrollmentsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return EnrollmentsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> EnrollmentsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return EnrollmentsWithStreamingResponse(self)

    def list(
        self,
        *,
        limit: int | Omit = omit,
        order: Literal["asc", "desc"] | Omit = omit,
        order_by: Literal["created_at", "updated_at"] | Omit = omit,
        page: Optional[str] | Omit = omit,
        updated_at_gt: Union[str, datetime, None] | Omit = omit,
        updated_at_gte: Union[str, datetime, None] | Omit = omit,
        updated_at_lt: Union[str, datetime, None] | Omit = omit,
        updated_at_lte: Union[str, datetime, None] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> SyncPageCursor[BetaAcademyEnrollment]:
        """List the Academy Enrollments of the organization's members.

        Each one shows a
        member's progress in one Claude Academy course.

        The list includes only current members' enrollments that count toward the
        organization. An enrollment usually counts toward the organization that the
        member was signed in to when they enrolled. An enrollment can leave the list
        without notice, such as when a member leaves the organization or deletes their
        Claude Academy data.

        **Accepted credentials:** an Admin API key with the `read:academy` scope.

        This endpoint is available to Claude Enterprise organizations only. It is not
        available to Claude Platform (Claude Console) organizations, or to organizations
        with HIPAA readiness enabled.

        Args:
          limit: Number of items to return per page.

              Defaults to `20`. Ranges from `1` to `1000`.

          order: Sort direction. Defaults to `desc`, newest first.

          order_by: Timestamp field to sort by. Defaults to `created_at`. Enrollments with the same
              timestamp are sorted by `id`.

          page: Optionally set to the `next_page` token from the previous response.

          updated_at_gt: Filter by `updated_at`, as an RFC 3339 timestamp. Set `order_by=updated_at` too.
              You can combine [gte], [gt], [lte] and [lt]. [gte] and [gt] also return
              enrollments updated slightly before the timestamp.

          updated_at_gte: Filter by `updated_at`, as an RFC 3339 timestamp. Set `order_by=updated_at` too.
              You can combine [gte], [gt], [lte] and [lt]. [gte] and [gt] also return
              enrollments updated slightly before the timestamp.

          updated_at_lt: Filter by `updated_at`, as an RFC 3339 timestamp. Set `order_by=updated_at` too.
              You can combine [gte], [gt], [lte] and [lt]. [gte] and [gt] also return
              enrollments updated slightly before the timestamp.

          updated_at_lte: Filter by `updated_at`, as an RFC 3339 timestamp. Set `order_by=updated_at` too.
              You can combine [gte], [gt], [lte] and [lt]. [gte] and [gt] also return
              enrollments updated slightly before the timestamp.

          betas: Optional header to specify the beta version(s) you want to use.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        extra_headers = {
            **strip_not_given({"anthropic-beta": ",".join(str(e) for e in betas) if is_given(betas) else not_given}),
            **(extra_headers or {}),
        }
        return self._get_api_list(
            "/v1/organizations/academy/enrollments",
            page=SyncPageCursor[BetaAcademyEnrollment],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "limit": limit,
                    "order": order,
                    "order_by": order_by,
                    "page": page,
                    "updated_at[gt]": updated_at_gt,
                    "updated_at[gte]": updated_at_gte,
                    "updated_at[lt]": updated_at_lt,
                    "updated_at[lte]": updated_at_lte,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.academy.enrollments.list",
                span_route="/v1/organizations/academy/enrollments",
            ),
            model=BetaAcademyEnrollment,
        )


class AsyncEnrollments(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncEnrollmentsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncEnrollmentsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncEnrollmentsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncEnrollmentsWithStreamingResponse(self)

    def list(
        self,
        *,
        limit: int | Omit = omit,
        order: Literal["asc", "desc"] | Omit = omit,
        order_by: Literal["created_at", "updated_at"] | Omit = omit,
        page: Optional[str] | Omit = omit,
        updated_at_gt: Union[str, datetime, None] | Omit = omit,
        updated_at_gte: Union[str, datetime, None] | Omit = omit,
        updated_at_lt: Union[str, datetime, None] | Omit = omit,
        updated_at_lte: Union[str, datetime, None] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncPaginator[BetaAcademyEnrollment, AsyncPageCursor[BetaAcademyEnrollment]]:
        """List the Academy Enrollments of the organization's members.

        Each one shows a
        member's progress in one Claude Academy course.

        The list includes only current members' enrollments that count toward the
        organization. An enrollment usually counts toward the organization that the
        member was signed in to when they enrolled. An enrollment can leave the list
        without notice, such as when a member leaves the organization or deletes their
        Claude Academy data.

        **Accepted credentials:** an Admin API key with the `read:academy` scope.

        This endpoint is available to Claude Enterprise organizations only. It is not
        available to Claude Platform (Claude Console) organizations, or to organizations
        with HIPAA readiness enabled.

        Args:
          limit: Number of items to return per page.

              Defaults to `20`. Ranges from `1` to `1000`.

          order: Sort direction. Defaults to `desc`, newest first.

          order_by: Timestamp field to sort by. Defaults to `created_at`. Enrollments with the same
              timestamp are sorted by `id`.

          page: Optionally set to the `next_page` token from the previous response.

          updated_at_gt: Filter by `updated_at`, as an RFC 3339 timestamp. Set `order_by=updated_at` too.
              You can combine [gte], [gt], [lte] and [lt]. [gte] and [gt] also return
              enrollments updated slightly before the timestamp.

          updated_at_gte: Filter by `updated_at`, as an RFC 3339 timestamp. Set `order_by=updated_at` too.
              You can combine [gte], [gt], [lte] and [lt]. [gte] and [gt] also return
              enrollments updated slightly before the timestamp.

          updated_at_lt: Filter by `updated_at`, as an RFC 3339 timestamp. Set `order_by=updated_at` too.
              You can combine [gte], [gt], [lte] and [lt]. [gte] and [gt] also return
              enrollments updated slightly before the timestamp.

          updated_at_lte: Filter by `updated_at`, as an RFC 3339 timestamp. Set `order_by=updated_at` too.
              You can combine [gte], [gt], [lte] and [lt]. [gte] and [gt] also return
              enrollments updated slightly before the timestamp.

          betas: Optional header to specify the beta version(s) you want to use.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        extra_headers = {
            **strip_not_given({"anthropic-beta": ",".join(str(e) for e in betas) if is_given(betas) else not_given}),
            **(extra_headers or {}),
        }
        return self._get_api_list(
            "/v1/organizations/academy/enrollments",
            page=AsyncPageCursor[BetaAcademyEnrollment],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "limit": limit,
                    "order": order,
                    "order_by": order_by,
                    "page": page,
                    "updated_at[gt]": updated_at_gt,
                    "updated_at[gte]": updated_at_gte,
                    "updated_at[lt]": updated_at_lt,
                    "updated_at[lte]": updated_at_lte,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.academy.enrollments.list",
                span_route="/v1/organizations/academy/enrollments",
            ),
            model=BetaAcademyEnrollment,
        )


class EnrollmentsWithRawResponse:
    def __init__(self, enrollments: Enrollments) -> None:
        self._enrollments = enrollments

        self.list = to_raw_response_wrapper(
            enrollments.list,
        )


class AsyncEnrollmentsWithRawResponse:
    def __init__(self, enrollments: AsyncEnrollments) -> None:
        self._enrollments = enrollments

        self.list = async_to_raw_response_wrapper(
            enrollments.list,
        )


class EnrollmentsWithStreamingResponse:
    def __init__(self, enrollments: Enrollments) -> None:
        self._enrollments = enrollments

        self.list = to_streamed_response_wrapper(
            enrollments.list,
        )


class AsyncEnrollmentsWithStreamingResponse:
    def __init__(self, enrollments: AsyncEnrollments) -> None:
        self._enrollments = enrollments

        self.list = async_to_streamed_response_wrapper(
            enrollments.list,
        )
