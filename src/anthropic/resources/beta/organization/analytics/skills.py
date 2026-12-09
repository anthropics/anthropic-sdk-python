from __future__ import annotations

from typing import List, Union, Optional
from datetime import date

import httpx2

from ....._types import Body, Omit, Query, Headers, NotGiven, SequenceNotStr, omit, not_given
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
from .....types.beta.organization import BetaAnalyticsOrder
from .....types.beta.organization.beta_analytics_order import BetaAnalyticsOrder
from .....types.beta.organization.beta_analytics_skill_activity import BetaAnalyticsSkillActivity
from .....types.beta.organization.beta_analytics_skill_group_by import BetaAnalyticsSkillGroupBy

__all__ = ["Skills", "AsyncSkills"]


class Skills(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> SkillsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return SkillsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> SkillsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return SkillsWithStreamingResponse(self)

    def list(
        self,
        *,
        date: Union[str, date, None] | Omit = omit,
        ending_date: Union[str, date, None] | Omit = omit,
        filter: Optional[SequenceNotStr[str]] | Omit = omit,
        group_by: Optional[List[BetaAnalyticsSkillGroupBy]] | Omit = omit,
        limit: Optional[int] | Omit = omit,
        order: Optional[BetaAnalyticsOrder] | Omit = omit,
        order_by: Optional[str] | Omit = omit,
        page: Optional[str] | Omit = omit,
        starting_date: Union[str, date, None] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> SyncPageCursor[BetaAnalyticsSkillActivity]:
        """
        Get per-skill usage for a given day, with cursor-based pagination.

        Returns skill usage metrics for the organization, sorted by skill name. Use
        `group_by[]` to break usage out per member, per RBAC group, or per product
        surface, and `filter[]` to scope results; the parameter descriptions list the
        supported dimensions. Available to organizations on a Claude Enterprise plan.
        Requires an API key with the `read:analytics` scope.

        Args:
          date: UTC date in YYYY-MM-DD format. The day to get skill usage for. Data is typically
              available with a 1-day lag (varies by query; the error for a too-recent date
              names the latest available day) and may be revised by a few percent over the
              following days. No earlier than 2026-01-01.

          ending_date: UTC date in YYYY-MM-DD format. End of the date range (exclusive); only valid
              with `starting_date`. Data is typically available with a 1-day lag (varies by
              query; the error for a too-recent date names the latest available day), so this
              can be at most today — which is also the default when omitted, resolved once
              when the first page is served and reused for the rest of the pagination
              sequence. At most 366 days after `starting_date`.

          filter: Filters as `dimension:value`, e.g. `filter[]=rbac_group_id:{id}`. Repeat the
              param for OR within a dimension and across dimensions for AND. Supported
              dimensions on this endpoint: `product`, `rbac_group_id`, `share_status`,
              `skill_name`, `user_id`. Value forms: `product` is one of `chat_cowork_unified`,
              `chat`, `claude_code`, `cowork`, or `office_agent`; `rbac_group_id` takes the
              tagged id (`rbac_group_...`, as emitted in responses and by the spend-limits
              API) or a bare group UUID, and matches users who held the group at any point
              during each covered UTC day (time-of-usage attribution); `share_status` is one
              of `organization`, `private`, or `public`; `skill_name` matches
              case-insensitively; `user_id` takes a tagged user id (`user_...`), as emitted in
              responses. An unsupported dimension returns 400. At most 100 entries.
              `chat_cowork_unified` is accepted as a `product` value only where Chat and
              Cowork unified is available.

          group_by: Dimensions to break results out by (e.g. `group_by[]=user_id`). Supported on
              this endpoint: `product`, `rbac_group_id`, `user_id`. Grouped rows carry the
              requested dimension values as additional fields and paginate like ungrouped
              responses via `next_page`; an unsupported dimension returns 400. `rbac_group_id`
              attributes a user to every group they held at any point during each covered UTC
              day, so grouped rows are not an exclusive partition and can sum above org-level
              totals. At most 100 entries.

          limit: Number of results per page (1-1000, default 100).

          order: Sort direction: `asc` or `desc`. Defaults to `asc` for the endpoint's sort
              column and to `desc` when `order_by` names a metric (a top-N ranking). Applies
              to `order_by`, or to the endpoint's default sort field when `order_by` is
              omitted.

          order_by: Sort field. Supported on this endpoint: `skill_name`, `attributed_list_price`,
              `distinct_user_count`, `estimated_overage_spend`, `invocation_count`. An
              unsupported value returns 400. The default is `skill_name`. Sending it, or
              `order` without `order_by`, returns 400 if the request also has `group_by[]` or
              a filter on `product`, `rbac_group_id`, or `user_id`.

          page: Opaque cursor from a previous response's `next_page` field.

          starting_date: UTC date in YYYY-MM-DD format. Start of a date range (inclusive). Enables rollup
              mode: one row per entity aggregated over the whole range — addable counters are
              summed across days, and a distinct count is never summed where summing could
              double-count (a field's range value is recomputed exactly over the window,
              approximate via HLL with typical error under 2%, null, or — for the
              creation-event counts, whose per-day values cannot overlap — a per-day sum that
              is itself exact; each field's own description says which). Use either `date` or
              `starting_date`, not both. Data is typically available with a 1-day lag (varies
              by query; the error for a too-recent date names the latest available day) and
              may be revised by a few percent over the following days. No earlier than
              2026-01-01.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        return self._get_api_list(
            "/v1/organizations/analytics/skills",
            page=SyncPageCursor[BetaAnalyticsSkillActivity],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "date": date,
                    "ending_date": ending_date,
                    "filter": filter,
                    "group_by": group_by,
                    "limit": limit,
                    "order": order,
                    "order_by": order_by,
                    "page": page,
                    "starting_date": starting_date,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.analytics.skills.list",
                span_route="/v1/organizations/analytics/skills",
                span_content_query_params=("filter",),
            ),
            model=BetaAnalyticsSkillActivity,
        )


class AsyncSkills(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncSkillsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncSkillsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncSkillsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncSkillsWithStreamingResponse(self)

    def list(
        self,
        *,
        date: Union[str, date, None] | Omit = omit,
        ending_date: Union[str, date, None] | Omit = omit,
        filter: Optional[SequenceNotStr[str]] | Omit = omit,
        group_by: Optional[List[BetaAnalyticsSkillGroupBy]] | Omit = omit,
        limit: Optional[int] | Omit = omit,
        order: Optional[BetaAnalyticsOrder] | Omit = omit,
        order_by: Optional[str] | Omit = omit,
        page: Optional[str] | Omit = omit,
        starting_date: Union[str, date, None] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncPaginator[BetaAnalyticsSkillActivity, AsyncPageCursor[BetaAnalyticsSkillActivity]]:
        """
        Get per-skill usage for a given day, with cursor-based pagination.

        Returns skill usage metrics for the organization, sorted by skill name. Use
        `group_by[]` to break usage out per member, per RBAC group, or per product
        surface, and `filter[]` to scope results; the parameter descriptions list the
        supported dimensions. Available to organizations on a Claude Enterprise plan.
        Requires an API key with the `read:analytics` scope.

        Args:
          date: UTC date in YYYY-MM-DD format. The day to get skill usage for. Data is typically
              available with a 1-day lag (varies by query; the error for a too-recent date
              names the latest available day) and may be revised by a few percent over the
              following days. No earlier than 2026-01-01.

          ending_date: UTC date in YYYY-MM-DD format. End of the date range (exclusive); only valid
              with `starting_date`. Data is typically available with a 1-day lag (varies by
              query; the error for a too-recent date names the latest available day), so this
              can be at most today — which is also the default when omitted, resolved once
              when the first page is served and reused for the rest of the pagination
              sequence. At most 366 days after `starting_date`.

          filter: Filters as `dimension:value`, e.g. `filter[]=rbac_group_id:{id}`. Repeat the
              param for OR within a dimension and across dimensions for AND. Supported
              dimensions on this endpoint: `product`, `rbac_group_id`, `share_status`,
              `skill_name`, `user_id`. Value forms: `product` is one of `chat_cowork_unified`,
              `chat`, `claude_code`, `cowork`, or `office_agent`; `rbac_group_id` takes the
              tagged id (`rbac_group_...`, as emitted in responses and by the spend-limits
              API) or a bare group UUID, and matches users who held the group at any point
              during each covered UTC day (time-of-usage attribution); `share_status` is one
              of `organization`, `private`, or `public`; `skill_name` matches
              case-insensitively; `user_id` takes a tagged user id (`user_...`), as emitted in
              responses. An unsupported dimension returns 400. At most 100 entries.
              `chat_cowork_unified` is accepted as a `product` value only where Chat and
              Cowork unified is available.

          group_by: Dimensions to break results out by (e.g. `group_by[]=user_id`). Supported on
              this endpoint: `product`, `rbac_group_id`, `user_id`. Grouped rows carry the
              requested dimension values as additional fields and paginate like ungrouped
              responses via `next_page`; an unsupported dimension returns 400. `rbac_group_id`
              attributes a user to every group they held at any point during each covered UTC
              day, so grouped rows are not an exclusive partition and can sum above org-level
              totals. At most 100 entries.

          limit: Number of results per page (1-1000, default 100).

          order: Sort direction: `asc` or `desc`. Defaults to `asc` for the endpoint's sort
              column and to `desc` when `order_by` names a metric (a top-N ranking). Applies
              to `order_by`, or to the endpoint's default sort field when `order_by` is
              omitted.

          order_by: Sort field. Supported on this endpoint: `skill_name`, `attributed_list_price`,
              `distinct_user_count`, `estimated_overage_spend`, `invocation_count`. An
              unsupported value returns 400. The default is `skill_name`. Sending it, or
              `order` without `order_by`, returns 400 if the request also has `group_by[]` or
              a filter on `product`, `rbac_group_id`, or `user_id`.

          page: Opaque cursor from a previous response's `next_page` field.

          starting_date: UTC date in YYYY-MM-DD format. Start of a date range (inclusive). Enables rollup
              mode: one row per entity aggregated over the whole range — addable counters are
              summed across days, and a distinct count is never summed where summing could
              double-count (a field's range value is recomputed exactly over the window,
              approximate via HLL with typical error under 2%, null, or — for the
              creation-event counts, whose per-day values cannot overlap — a per-day sum that
              is itself exact; each field's own description says which). Use either `date` or
              `starting_date`, not both. Data is typically available with a 1-day lag (varies
              by query; the error for a too-recent date names the latest available day) and
              may be revised by a few percent over the following days. No earlier than
              2026-01-01.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        return self._get_api_list(
            "/v1/organizations/analytics/skills",
            page=AsyncPageCursor[BetaAnalyticsSkillActivity],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "date": date,
                    "ending_date": ending_date,
                    "filter": filter,
                    "group_by": group_by,
                    "limit": limit,
                    "order": order,
                    "order_by": order_by,
                    "page": page,
                    "starting_date": starting_date,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.analytics.skills.list",
                span_route="/v1/organizations/analytics/skills",
                span_content_query_params=("filter",),
            ),
            model=BetaAnalyticsSkillActivity,
        )


class SkillsWithRawResponse:
    def __init__(self, skills: Skills) -> None:
        self._skills = skills

        self.list = to_raw_response_wrapper(
            skills.list,
        )


class AsyncSkillsWithRawResponse:
    def __init__(self, skills: AsyncSkills) -> None:
        self._skills = skills

        self.list = async_to_raw_response_wrapper(
            skills.list,
        )


class SkillsWithStreamingResponse:
    def __init__(self, skills: Skills) -> None:
        self._skills = skills

        self.list = to_streamed_response_wrapper(
            skills.list,
        )


class AsyncSkillsWithStreamingResponse:
    def __init__(self, skills: AsyncSkills) -> None:
        self._skills = skills

        self.list = async_to_streamed_response_wrapper(
            skills.list,
        )
