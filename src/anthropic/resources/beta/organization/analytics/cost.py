from __future__ import annotations

from typing import List, Union, Optional
from datetime import datetime
from itertools import chain

import httpx2

from ....._types import Body, Omit, Query, Headers, NotGiven, SequenceNotStr, omit, not_given
from ....._utils import is_given, strip_not_given
from ....._compat import cached_property
from ....._resource import SyncAPIResource, AsyncAPIResource
from ....._response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from .....pagination import SyncReportPageCursor, AsyncReportPageCursor
from ....._base_client import AsyncPaginator, make_request_options
from .....types.anthropic_beta_param import AnthropicBetaParam
from .....types.beta.organization.analytics import cost_list_params
from .....types.beta.organization.beta_analytics_speed import BetaAnalyticsSpeed
from .....types.beta.organization.beta_analytics_actor_type import BetaAnalyticsActorType
from .....types.beta.organization.beta_analytics_service_tier import BetaAnalyticsServiceTier
from .....types.beta.organization.beta_analytics_context_window import BetaAnalyticsContextWindow
from .....types.beta.organization.beta_analytics_time_bucket_width import BetaAnalyticsTimeBucketWidth
from .....types.beta.organization.analytics.beta_analytics_cost_item import BetaAnalyticsCostItem
from .....types.beta.organization.beta_analytics_claude_tag_category import BetaAnalyticsClaudeTagCategory
from .....types.beta.organization.beta_analytics_inference_geo_filter import BetaAnalyticsInferenceGeoFilter
from .....types.beta.organization.beta_analytics_usage_cost_sort_order import BetaAnalyticsUsageCostSortOrder
from .....types.beta.organization.analytics.beta_analytics_cost_group_by import BetaAnalyticsCostGroupBy
from .....types.beta.organization.analytics.beta_analytics_cost_order_by import BetaAnalyticsCostOrderBy
from .....types.beta.organization.beta_analytics_usage_cost_product_filter import BetaAnalyticsUsageCostProductFilter

__all__ = ["Cost", "AsyncCost"]


class Cost(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> CostWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return CostWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> CostWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return CostWithStreamingResponse(self)

    def list(
        self,
        *,
        starting_at: Union[str, datetime],
        actor_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        actor_types: Optional[List[BetaAnalyticsActorType]] | Omit = omit,
        agent_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        api_key_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        claude_project_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        claude_tag_categories: Optional[List[BetaAnalyticsClaudeTagCategory]] | Omit = omit,
        claude_tag_user_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        context_windows: Optional[List[BetaAnalyticsContextWindow]] | Omit = omit,
        deployment_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        ending_at: Union[str, datetime, None] | Omit = omit,
        environment_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        exclude_deleted_users: bool | Omit = omit,
        group_by: Optional[List[Union[BetaAnalyticsCostGroupBy, str]]] | Omit = omit,
        inference_geos: Optional[List[BetaAnalyticsInferenceGeoFilter]] | Omit = omit,
        limit: int | Omit = omit,
        models: Optional[SequenceNotStr[str]] | Omit = omit,
        order: BetaAnalyticsUsageCostSortOrder | Omit = omit,
        order_by: BetaAnalyticsCostOrderBy | Omit = omit,
        organization_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        page: Optional[str] | Omit = omit,
        products: Optional[List[BetaAnalyticsUsageCostProductFilter]] | Omit = omit,
        rbac_group_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        service_tiers: Optional[List[BetaAnalyticsServiceTier]] | Omit = omit,
        session_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        slack_channel_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        speeds: Optional[List[BetaAnalyticsSpeed]] | Omit = omit,
        tags: cost_list_params.Tags | Omit = omit,
        time_bucket_width: Optional[BetaAnalyticsTimeBucketWidth] | Omit = omit,
        user_profile_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        workspace_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> SyncReportPageCursor[BetaAnalyticsCostItem]:
        """
        Get cost in USD across a date range, broken out by dimension.

        Returns one row per combination of the requested `group_by[]` dimensions (and
        time bucket, when `time_bucket_width` is set) that has cost in the range, ranked
        by spend or ordered by time bucket; every combination is returned across pages.
        With no `group_by[]` and no `time_bucket_width`, a single row aggregates the
        whole range. Includes all cost, whether or not it is attributable to a seat
        user. Requires an API key with the `read:analytics` scope, or an Admin API key.
        This endpoint is in beta and is not available to organizations with HIPAA
        readiness enabled: their API requests return a 400 error. A parent
        organization's report across its child organizations leaves out the child
        organizations that have HIPAA readiness enabled. If the parent has child
        organizations and all of them have HIPAA readiness enabled, the request returns
        a 400 error.

        Args:
          starting_at: Start of range, inclusive. RFC 3339 tz-aware. Must be no earlier than
              2026-01-01T00:00:00Z and, on the first page, on a UTC day no more than 456 days
              before the current UTC day.

          actor_ids: Filter to usage attributed to specific identities, by tagged ID: a `user_...`,
              `svac_...` (service account), or `apikey_...` ID. An `apikey_` entry matches
              only usage attributed to the key itself, not usage on that key attributed to a
              user or service account (use `api_key_ids[]` for every request a key
              authenticated). Federated identities have no tagged ID; select them with
              `actor_types[]`. Use `group_by[]=actor` to break out per-identity values.

          actor_types: Filter to usage attributed to specific kinds of identity. Use
              `group_by[]=actor_type` to break out per-kind values.

          agent_ids: Filter to usage incurred by sessions of specific Claude Managed Agents agents.
              Use `group_by[]=agent_id` to break out per-agent values.

          api_key_ids: Filter to usage authenticated by specific API keys, by tagged API key ID
              (`apikey_...`), whichever identity the usage is attributed to. Include an empty
              entry (`api_key_ids[]=`) to also match usage that no API key authenticated. Use
              `group_by[]=api_key_id` to break out per-key values; usage without a key has a
              null `api_key_id`.

          claude_project_ids: Filter to usage in specific claude.ai Projects, by Project ID (for example
              `claude_proj_...` or `chan_...`), matched exactly. Usage outside a Project never
              matches. Use `group_by[]=claude_project_id` to break out per-Project values.

          claude_tag_categories: Filter to Claude Tag (Claude in Slack) usage in specific spend categories. Usage
              with no category never matches. Use `group_by[]=claude_tag_category` to break
              out per-category values.

          claude_tag_user_ids: Filter to Claude Tag (Claude in Slack) usage attributed to specific Slack users,
              by Slack user ID (for example `U0123ABCDEF`), not claude.ai user ID. Usage that
              is not Claude Tag, and Claude Tag usage not attributed to a single user, never
              matches. Use `group_by[]=claude_tag_user_id` to break out per-user values.

          context_windows: Filter to specific context-window pricing tiers. Use `group_by[]=context_window`
              to break out per-tier values.

          deployment_ids: Filter to usage incurred by Claude Managed Agents sessions that specific
              deployments started. Use `group_by[]=deployment_id` to break out per-deployment
              values.

          ending_at: End of range, exclusive. Required when `time_bucket_width` is set. Without
              `time_bucket_width`, defaults to the earlier of now and `starting_at` + 31 days.
              The range may span at most 31 days. With `claude_project_id` or a tag in
              `group_by[]`, the limit can be lower and `ending_at` can be required: see the
              `claude_project_id` row field and `group_by[]`. A `starting_at` or `ending_at`
              in the last second of a minute, such as 23:59:59, counts as the start of the
              next minute.

          environment_ids: Filter to usage incurred by Claude Managed Agents sessions that ran in specific
              environments. Use `group_by[]=environment_id` to break out per-environment
              values.

          exclude_deleted_users: If true, omit rows whose `actor` is a `user_actor` with `deleted: true`.
              Requires `group_by[]=actor`. Rows for other actor types, and rows whose `actor`
              is null, are always kept. A page may contain fewer than `limit` rows; use
              `has_more` and `next_page` to paginate as usual.

          group_by: Dimensions to break cost out by (at most 5, not counting `cost_type` and
              `token_type`): one row per combination of their values with cost in the range
              (and per time bucket, when `time_bucket_width` is set), every combination
              returned across pages rather than a capped top set. `cost_type` and `token_type`
              do not count toward `limit`: `cost_type` returns one row per cost component
              (tokens, web search, code execution, and `session_usage`, Claude Managed Agents
              session time); `token_type` returns one row per token type, each with
              `cost_type: "tokens"`; combining both returns the per-token-type rows plus the
              web-search, code-execution and session-usage rows. When omitted, a single row
              aggregates the whole range. Also takes up to 5 claude.ai Project tags, as
              `tags.claude_project[<key>]`, such as `tags.claude_project[cost_code]`; these
              don't count toward the 5 dimensions. `tags.claude_apps[<key>]` tags work the
              same way, and the two kinds share the limit of 5. A `tags.claude_apps[<key>]`
              tag shows the chat or session's value for usage with no `claude_project_id`, and
              otherwise the Project's value. If the Project has no value for the key, it's
              null. A value set on a chat or session while it's in that Project may or may not
              count. With `time_bucket_width` "1h" or "1m", `group_by[]` takes only 1 tag.
              Grouping by a tag has the date-range limits given on the `claude_project_id` row
              field, and cannot be combined with `group_by[]=rbac_group_id` or the
              `rbac_group_ids[]` filter. For those date-range limits, one
              `tags.claude_apps[<key>]` key counts as grouping by Project. Beside
              `claude_project_id`, it needs daily buckets or none. Beside a Project tag or
              another `tags.claude_apps[<key>]` key, it counts as another dimension for those
              limits, though not toward the 5 dimensions. For a parent organization's API key,
              or where the organization can't use these tags, a request that groups by one
              gets a 400.

          inference_geos: Filter to specific inference regions. `not_available` matches rows where the
              region is unset. Use `group_by[]=inference_geo` to break out per-region values.

          limit: Number of rows per page (1-1000, default 20). `cost_type`/`token_type` fan-out
              rows (cost endpoint only) do not count toward this limit, so `data` can exceed
              it.

          models: Models to include. Defaults to all models. Use `group_by[]=model` to break out
              per-model values.

          order: Sort direction of the `order_by` metric, or of the time buckets when `order_by`
              is `time` and `time_bucket_width` is set. Defaults to `desc`.

          order_by: Row order. A metric ranks rows by that metric in the `order` direction. `time`
              orders rows by time bucket in the `order` direction (newest first by default)
              and, within a bucket, by `amount`, highest first. `time` takes effect only with
              `time_bucket_width`; without it, `time` is the same as `amount`. Defaults to
              `amount`.

          organization_ids: Filter a parent organization's report to specific child organizations, by
              organization UUID or `org_` ID; an ID that is not one of its child organizations
              matches nothing. The report leaves out child organizations with HIPAA readiness
              enabled, and naming one returns a 400 error. Requires an API key created at the
              parent organization level. Use `group_by[]=organization_id` to break out
              per-organization values.

          page: Opaque cursor from a previous response's `next_page` field.

          products: Product surfaces to include. Defaults to all products.

          rbac_group_ids: Filter to usage attributed to specific RBAC groups. Accepts tagged RBAC group
              IDs (`rbac_group_...`) or bare group UUIDs. A row matches when the user belonged
              to any of the listed groups on the (UTC) day the usage occurred; usage with no
              group attribution never matches.

          service_tiers: Filter to specific service tiers. Use `group_by[]=service_tier` to break out
              per-tier values.

          session_ids: Filter to usage incurred by specific Claude Managed Agents sessions, by tagged
              session ID (`sesn_...`). Use `group_by[]=session_id` to break out per-session
              values.

          slack_channel_ids: Filter to usage originating from specific Slack channels. Use
              `group_by[]=slack_channel_id` to break out per-channel values.

          speeds: Filter to fast or standard inference mode. Use `group_by[]=speed` to break out
              per-mode values.

          tags: Filters by tag value. `tags[claude_project][cost_code][]=CC4410` matches the
              tags of the claude.ai Project the usage ran in.
              `tags[claude_apps][cost_code][]=CC4410` matches the value that
              `tags.claude_apps[cost_code]` shows in `group_by[]`. Values for one key combine
              with OR, and different keys combine with AND. An empty value matches usage with
              no value for that key. A request may hold at most 20 values across all keys. A
              filter's keys and values are part of the URL, so they can appear in request
              logs. For a parent organization's API key, or where the organization can't use
              these tags, a request with this filter gets a 400.

          time_bucket_width: Time-bucket granularity. When set, rows are returned per time bucket (one per
              bucket and dimension combination with usage) and each row's `starting_at` and
              `ending_at` are that bucket's bounds; the time bucket counts toward `limit`.
              `ending_at` is required when `time_bucket_width` is set, and with
              `time_bucket_width="1m"` the range may span at most 24 hours, or 6 hours when
              `group_by[]` has `claude_project_id` or a tag. When omitted, each row aggregates
              the requested range with `starting_at` and `ending_at` each rounded down to the
              hour.

          user_profile_ids: Filter to usage attributed to specific user profiles, by tagged user profile ID
              (`uprof_...`). Use `group_by[]=user_profile_id` to break out per-profile values.

          workspace_ids: Filter to usage in specific workspaces, by tagged workspace ID (`wrkspc_...`).
              Use `group_by[]=workspace_id` to break out per-workspace values.

          betas: This endpoint is in beta: requests must send `analytics-usage-cost-2026-08-24`
              in this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["analytics-usage-cost-2026-08-24"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "analytics-usage-cost-2026-08-24", **(extra_headers or {})}
        return self._get_api_list(
            "/v1/organizations/analytics/cost",
            page=SyncReportPageCursor[BetaAnalyticsCostItem],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "starting_at": starting_at,
                    "actor_ids": actor_ids,
                    "actor_types": actor_types,
                    "agent_ids": agent_ids,
                    "api_key_ids": api_key_ids,
                    "claude_project_ids": claude_project_ids,
                    "claude_tag_categories": claude_tag_categories,
                    "claude_tag_user_ids": claude_tag_user_ids,
                    "context_windows": context_windows,
                    "deployment_ids": deployment_ids,
                    "ending_at": ending_at,
                    "environment_ids": environment_ids,
                    "exclude_deleted_users": exclude_deleted_users,
                    "group_by": group_by,
                    "inference_geos": inference_geos,
                    "limit": limit,
                    "models": models,
                    "order": order,
                    "order_by": order_by,
                    "organization_ids": organization_ids,
                    "page": page,
                    "products": products,
                    "rbac_group_ids": rbac_group_ids,
                    "service_tiers": service_tiers,
                    "session_ids": session_ids,
                    "slack_channel_ids": slack_channel_ids,
                    "speeds": speeds,
                    "tags": tags,
                    "time_bucket_width": time_bucket_width,
                    "user_profile_ids": user_profile_ids,
                    "workspace_ids": workspace_ids,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.analytics.cost.list",
                span_route="/v1/organizations/analytics/cost",
            ),
            model=BetaAnalyticsCostItem,
        )


class AsyncCost(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncCostWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncCostWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncCostWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncCostWithStreamingResponse(self)

    def list(
        self,
        *,
        starting_at: Union[str, datetime],
        actor_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        actor_types: Optional[List[BetaAnalyticsActorType]] | Omit = omit,
        agent_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        api_key_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        claude_project_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        claude_tag_categories: Optional[List[BetaAnalyticsClaudeTagCategory]] | Omit = omit,
        claude_tag_user_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        context_windows: Optional[List[BetaAnalyticsContextWindow]] | Omit = omit,
        deployment_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        ending_at: Union[str, datetime, None] | Omit = omit,
        environment_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        exclude_deleted_users: bool | Omit = omit,
        group_by: Optional[List[Union[BetaAnalyticsCostGroupBy, str]]] | Omit = omit,
        inference_geos: Optional[List[BetaAnalyticsInferenceGeoFilter]] | Omit = omit,
        limit: int | Omit = omit,
        models: Optional[SequenceNotStr[str]] | Omit = omit,
        order: BetaAnalyticsUsageCostSortOrder | Omit = omit,
        order_by: BetaAnalyticsCostOrderBy | Omit = omit,
        organization_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        page: Optional[str] | Omit = omit,
        products: Optional[List[BetaAnalyticsUsageCostProductFilter]] | Omit = omit,
        rbac_group_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        service_tiers: Optional[List[BetaAnalyticsServiceTier]] | Omit = omit,
        session_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        slack_channel_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        speeds: Optional[List[BetaAnalyticsSpeed]] | Omit = omit,
        tags: cost_list_params.Tags | Omit = omit,
        time_bucket_width: Optional[BetaAnalyticsTimeBucketWidth] | Omit = omit,
        user_profile_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        workspace_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncPaginator[BetaAnalyticsCostItem, AsyncReportPageCursor[BetaAnalyticsCostItem]]:
        """
        Get cost in USD across a date range, broken out by dimension.

        Returns one row per combination of the requested `group_by[]` dimensions (and
        time bucket, when `time_bucket_width` is set) that has cost in the range, ranked
        by spend or ordered by time bucket; every combination is returned across pages.
        With no `group_by[]` and no `time_bucket_width`, a single row aggregates the
        whole range. Includes all cost, whether or not it is attributable to a seat
        user. Requires an API key with the `read:analytics` scope, or an Admin API key.
        This endpoint is in beta and is not available to organizations with HIPAA
        readiness enabled: their API requests return a 400 error. A parent
        organization's report across its child organizations leaves out the child
        organizations that have HIPAA readiness enabled. If the parent has child
        organizations and all of them have HIPAA readiness enabled, the request returns
        a 400 error.

        Args:
          starting_at: Start of range, inclusive. RFC 3339 tz-aware. Must be no earlier than
              2026-01-01T00:00:00Z and, on the first page, on a UTC day no more than 456 days
              before the current UTC day.

          actor_ids: Filter to usage attributed to specific identities, by tagged ID: a `user_...`,
              `svac_...` (service account), or `apikey_...` ID. An `apikey_` entry matches
              only usage attributed to the key itself, not usage on that key attributed to a
              user or service account (use `api_key_ids[]` for every request a key
              authenticated). Federated identities have no tagged ID; select them with
              `actor_types[]`. Use `group_by[]=actor` to break out per-identity values.

          actor_types: Filter to usage attributed to specific kinds of identity. Use
              `group_by[]=actor_type` to break out per-kind values.

          agent_ids: Filter to usage incurred by sessions of specific Claude Managed Agents agents.
              Use `group_by[]=agent_id` to break out per-agent values.

          api_key_ids: Filter to usage authenticated by specific API keys, by tagged API key ID
              (`apikey_...`), whichever identity the usage is attributed to. Include an empty
              entry (`api_key_ids[]=`) to also match usage that no API key authenticated. Use
              `group_by[]=api_key_id` to break out per-key values; usage without a key has a
              null `api_key_id`.

          claude_project_ids: Filter to usage in specific claude.ai Projects, by Project ID (for example
              `claude_proj_...` or `chan_...`), matched exactly. Usage outside a Project never
              matches. Use `group_by[]=claude_project_id` to break out per-Project values.

          claude_tag_categories: Filter to Claude Tag (Claude in Slack) usage in specific spend categories. Usage
              with no category never matches. Use `group_by[]=claude_tag_category` to break
              out per-category values.

          claude_tag_user_ids: Filter to Claude Tag (Claude in Slack) usage attributed to specific Slack users,
              by Slack user ID (for example `U0123ABCDEF`), not claude.ai user ID. Usage that
              is not Claude Tag, and Claude Tag usage not attributed to a single user, never
              matches. Use `group_by[]=claude_tag_user_id` to break out per-user values.

          context_windows: Filter to specific context-window pricing tiers. Use `group_by[]=context_window`
              to break out per-tier values.

          deployment_ids: Filter to usage incurred by Claude Managed Agents sessions that specific
              deployments started. Use `group_by[]=deployment_id` to break out per-deployment
              values.

          ending_at: End of range, exclusive. Required when `time_bucket_width` is set. Without
              `time_bucket_width`, defaults to the earlier of now and `starting_at` + 31 days.
              The range may span at most 31 days. With `claude_project_id` or a tag in
              `group_by[]`, the limit can be lower and `ending_at` can be required: see the
              `claude_project_id` row field and `group_by[]`. A `starting_at` or `ending_at`
              in the last second of a minute, such as 23:59:59, counts as the start of the
              next minute.

          environment_ids: Filter to usage incurred by Claude Managed Agents sessions that ran in specific
              environments. Use `group_by[]=environment_id` to break out per-environment
              values.

          exclude_deleted_users: If true, omit rows whose `actor` is a `user_actor` with `deleted: true`.
              Requires `group_by[]=actor`. Rows for other actor types, and rows whose `actor`
              is null, are always kept. A page may contain fewer than `limit` rows; use
              `has_more` and `next_page` to paginate as usual.

          group_by: Dimensions to break cost out by (at most 5, not counting `cost_type` and
              `token_type`): one row per combination of their values with cost in the range
              (and per time bucket, when `time_bucket_width` is set), every combination
              returned across pages rather than a capped top set. `cost_type` and `token_type`
              do not count toward `limit`: `cost_type` returns one row per cost component
              (tokens, web search, code execution, and `session_usage`, Claude Managed Agents
              session time); `token_type` returns one row per token type, each with
              `cost_type: "tokens"`; combining both returns the per-token-type rows plus the
              web-search, code-execution and session-usage rows. When omitted, a single row
              aggregates the whole range. Also takes up to 5 claude.ai Project tags, as
              `tags.claude_project[<key>]`, such as `tags.claude_project[cost_code]`; these
              don't count toward the 5 dimensions. `tags.claude_apps[<key>]` tags work the
              same way, and the two kinds share the limit of 5. A `tags.claude_apps[<key>]`
              tag shows the chat or session's value for usage with no `claude_project_id`, and
              otherwise the Project's value. If the Project has no value for the key, it's
              null. A value set on a chat or session while it's in that Project may or may not
              count. With `time_bucket_width` "1h" or "1m", `group_by[]` takes only 1 tag.
              Grouping by a tag has the date-range limits given on the `claude_project_id` row
              field, and cannot be combined with `group_by[]=rbac_group_id` or the
              `rbac_group_ids[]` filter. For those date-range limits, one
              `tags.claude_apps[<key>]` key counts as grouping by Project. Beside
              `claude_project_id`, it needs daily buckets or none. Beside a Project tag or
              another `tags.claude_apps[<key>]` key, it counts as another dimension for those
              limits, though not toward the 5 dimensions. For a parent organization's API key,
              or where the organization can't use these tags, a request that groups by one
              gets a 400.

          inference_geos: Filter to specific inference regions. `not_available` matches rows where the
              region is unset. Use `group_by[]=inference_geo` to break out per-region values.

          limit: Number of rows per page (1-1000, default 20). `cost_type`/`token_type` fan-out
              rows (cost endpoint only) do not count toward this limit, so `data` can exceed
              it.

          models: Models to include. Defaults to all models. Use `group_by[]=model` to break out
              per-model values.

          order: Sort direction of the `order_by` metric, or of the time buckets when `order_by`
              is `time` and `time_bucket_width` is set. Defaults to `desc`.

          order_by: Row order. A metric ranks rows by that metric in the `order` direction. `time`
              orders rows by time bucket in the `order` direction (newest first by default)
              and, within a bucket, by `amount`, highest first. `time` takes effect only with
              `time_bucket_width`; without it, `time` is the same as `amount`. Defaults to
              `amount`.

          organization_ids: Filter a parent organization's report to specific child organizations, by
              organization UUID or `org_` ID; an ID that is not one of its child organizations
              matches nothing. The report leaves out child organizations with HIPAA readiness
              enabled, and naming one returns a 400 error. Requires an API key created at the
              parent organization level. Use `group_by[]=organization_id` to break out
              per-organization values.

          page: Opaque cursor from a previous response's `next_page` field.

          products: Product surfaces to include. Defaults to all products.

          rbac_group_ids: Filter to usage attributed to specific RBAC groups. Accepts tagged RBAC group
              IDs (`rbac_group_...`) or bare group UUIDs. A row matches when the user belonged
              to any of the listed groups on the (UTC) day the usage occurred; usage with no
              group attribution never matches.

          service_tiers: Filter to specific service tiers. Use `group_by[]=service_tier` to break out
              per-tier values.

          session_ids: Filter to usage incurred by specific Claude Managed Agents sessions, by tagged
              session ID (`sesn_...`). Use `group_by[]=session_id` to break out per-session
              values.

          slack_channel_ids: Filter to usage originating from specific Slack channels. Use
              `group_by[]=slack_channel_id` to break out per-channel values.

          speeds: Filter to fast or standard inference mode. Use `group_by[]=speed` to break out
              per-mode values.

          tags: Filters by tag value. `tags[claude_project][cost_code][]=CC4410` matches the
              tags of the claude.ai Project the usage ran in.
              `tags[claude_apps][cost_code][]=CC4410` matches the value that
              `tags.claude_apps[cost_code]` shows in `group_by[]`. Values for one key combine
              with OR, and different keys combine with AND. An empty value matches usage with
              no value for that key. A request may hold at most 20 values across all keys. A
              filter's keys and values are part of the URL, so they can appear in request
              logs. For a parent organization's API key, or where the organization can't use
              these tags, a request with this filter gets a 400.

          time_bucket_width: Time-bucket granularity. When set, rows are returned per time bucket (one per
              bucket and dimension combination with usage) and each row's `starting_at` and
              `ending_at` are that bucket's bounds; the time bucket counts toward `limit`.
              `ending_at` is required when `time_bucket_width` is set, and with
              `time_bucket_width="1m"` the range may span at most 24 hours, or 6 hours when
              `group_by[]` has `claude_project_id` or a tag. When omitted, each row aggregates
              the requested range with `starting_at` and `ending_at` each rounded down to the
              hour.

          user_profile_ids: Filter to usage attributed to specific user profiles, by tagged user profile ID
              (`uprof_...`). Use `group_by[]=user_profile_id` to break out per-profile values.

          workspace_ids: Filter to usage in specific workspaces, by tagged workspace ID (`wrkspc_...`).
              Use `group_by[]=workspace_id` to break out per-workspace values.

          betas: This endpoint is in beta: requests must send `analytics-usage-cost-2026-08-24`
              in this header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["analytics-usage-cost-2026-08-24"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "analytics-usage-cost-2026-08-24", **(extra_headers or {})}
        return self._get_api_list(
            "/v1/organizations/analytics/cost",
            page=AsyncReportPageCursor[BetaAnalyticsCostItem],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "starting_at": starting_at,
                    "actor_ids": actor_ids,
                    "actor_types": actor_types,
                    "agent_ids": agent_ids,
                    "api_key_ids": api_key_ids,
                    "claude_project_ids": claude_project_ids,
                    "claude_tag_categories": claude_tag_categories,
                    "claude_tag_user_ids": claude_tag_user_ids,
                    "context_windows": context_windows,
                    "deployment_ids": deployment_ids,
                    "ending_at": ending_at,
                    "environment_ids": environment_ids,
                    "exclude_deleted_users": exclude_deleted_users,
                    "group_by": group_by,
                    "inference_geos": inference_geos,
                    "limit": limit,
                    "models": models,
                    "order": order,
                    "order_by": order_by,
                    "organization_ids": organization_ids,
                    "page": page,
                    "products": products,
                    "rbac_group_ids": rbac_group_ids,
                    "service_tiers": service_tiers,
                    "session_ids": session_ids,
                    "slack_channel_ids": slack_channel_ids,
                    "speeds": speeds,
                    "tags": tags,
                    "time_bucket_width": time_bucket_width,
                    "user_profile_ids": user_profile_ids,
                    "workspace_ids": workspace_ids,
                },
                qualifiers={"beta": "true"},
                span_name="anthropic.organization.analytics.cost.list",
                span_route="/v1/organizations/analytics/cost",
            ),
            model=BetaAnalyticsCostItem,
        )


class CostWithRawResponse:
    def __init__(self, cost: Cost) -> None:
        self._cost = cost

        self.list = to_raw_response_wrapper(
            cost.list,
        )


class AsyncCostWithRawResponse:
    def __init__(self, cost: AsyncCost) -> None:
        self._cost = cost

        self.list = async_to_raw_response_wrapper(
            cost.list,
        )


class CostWithStreamingResponse:
    def __init__(self, cost: Cost) -> None:
        self._cost = cost

        self.list = to_streamed_response_wrapper(
            cost.list,
        )


class AsyncCostWithStreamingResponse:
    def __init__(self, cost: AsyncCost) -> None:
        self._cost = cost

        self.list = async_to_streamed_response_wrapper(
            cost.list,
        )
