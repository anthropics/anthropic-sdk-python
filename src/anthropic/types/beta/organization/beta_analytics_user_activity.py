from typing import Optional
from datetime import date

from ...._models import BaseModel
from .beta_analytics_user import BetaAnalyticsUser
from .beta_analytics_chat_metrics import BetaAnalyticsChatMetrics
from .beta_analytics_cowork_metrics import BetaAnalyticsCoworkMetrics
from .beta_analytics_design_metrics import BetaAnalyticsDesignMetrics
from .beta_analytics_office_metrics import BetaAnalyticsOfficeMetrics
from .beta_analytics_science_metrics import BetaAnalyticsScienceMetrics
from .beta_analytics_claude_tag_metrics import BetaAnalyticsClaudeTagMetrics
from .beta_analytics_claude_code_metrics import BetaAnalyticsClaudeCodeMetrics
from .beta_analytics_chat_cowork_unified_metrics import BetaAnalyticsChatCoworkUnifiedMetrics

__all__ = ["BetaAnalyticsUserActivity"]


class BetaAnalyticsUserActivity(BaseModel):
    """Per-user activity data for a given day."""

    chat_metrics: BetaAnalyticsChatMetrics
    """Claude.ai activity metrics for a single user on a given day."""

    claude_apps_tagged_request_count: Optional[int] = None
    """
    Number of the user's requests to Claude models that ran under a tag, across all
    products. A request in a project counts if the project has a tag. Any other
    request counts if its chat or session has one. A recent day's count can still
    grow. Null if tags aren't available to the organization, the date range is over
    31 days, rows are grouped, the request filters by `rbac_group_id` or
    `project_id`, or the counts can't be read.
    """

    claude_code_metrics: BetaAnalyticsClaudeCodeMetrics
    """Claude Code activity metrics for a single user on a given day."""

    connector_file_download_count: Optional[int] = None
    """Number of completed connector file downloads by the user, into any product.

    File content that a connector takes or returns inside a tool call does not
    count, which leaves out the Google Drive, Gmail and Microsoft 365 connectors. A
    transfer on a day when the user had no other activity is not reported. Null if
    the organization has a customer-managed encryption key, on a row filtered by
    project, when no covered day was measured, and when the value cannot be read for
    the request. Counted from 2026-12-14; a date range that starts earlier covers
    only the days since.
    """

    connector_file_upload_count: Optional[int] = None
    """Number of completed connector file uploads by the user, from any product.

    File content that a connector takes or returns inside a tool call does not
    count, which leaves out the Google Drive, Gmail and Microsoft 365 connectors. A
    transfer on a day when the user had no other activity is not reported. Null if
    the organization has a customer-managed encryption key, on a row filtered by
    project, when no covered day was measured, and when the value cannot be read for
    the request. Counted from 2026-12-14; a date range that starts earlier covers
    only the days since.
    """

    cowork_metrics: BetaAnalyticsCoworkMetrics
    """Cowork activity metrics for a single user on a given day."""

    design_metrics: BetaAnalyticsDesignMetrics
    """Claude Design activity metrics for a single user on a given day."""

    distinct_user_count: Optional[int] = None
    """Number of distinct active users represented by this row.

    Only set for grouped rollups (`group_by[]`); null for per-user rows. In
    date-range mode, recomputed as an exact distinct count of the group's active
    members over the requested window, never a sum of per-day values.
    """

    office_metrics: BetaAnalyticsOfficeMetrics
    """
    Office Agent activity metrics for a single user on a given day, broken out by
    Office product.
    """

    science_metrics: BetaAnalyticsScienceMetrics
    """Claude Science activity metrics for a single user on a given day."""

    user: Optional[BetaAnalyticsUser] = None
    """The user this row describes. Null on rows aggregated across users."""

    web_search_count: int
    """Number of web searches performed"""

    chat_cowork_unified_metrics: Optional[BetaAnalyticsChatCoworkUnifiedMetrics] = None
    """
    Activity recorded while the member had Chat and Cowork unified (Cowork's
    features inside claude.ai chat) turned on, split into `chat` (chat activity) and
    `sessions` (Cowork activity). Omitted from the response where Chat and Cowork
    unified is not available.
    """

    claude_tag_metrics: Optional[BetaAnalyticsClaudeTagMetrics] = None
    """Claude Tag activity in Slack by a user who has linked a Claude account.

    Activity by Slack users who have not linked an account appears only in the
    `/summaries` Claude Tag counts, so these rows do not add up to those counts.
    Omitted from the response on deployments that do not offer Claude Tag reporting.
    """

    last_activity_date: Optional[date] = None
    """
    Most recent UTC day (YYYY-MM-DD) on which the user had any counted activity,
    within the requested window: equal to the requested `date` in single-day mode,
    and to the latest active day from `starting_date` (inclusive) to `ending_date`
    (exclusive) in date-range rollup mode — never a day earlier than the window
    start. On filtered requests (`filter[]`) only days matching the filter count:
    with `filter[]=rbac_group_id:{id}` it is the last day the user was active while
    a member of that group, consistent with the row's other metrics. On grouped
    (`group_by[]`) rows it is the latest day any member of the group was active (the
    requested `date` in single-day mode). Omitted from the response while
    last-activity reporting is not enabled for this organization.
    """

    rbac_group_id: Optional[str] = None
    """
    Tagged RBAC group identifier (`rbac_group_...`), matching the spend-limits API
    spelling. Present only when the request grouped by `rbac_group_id`.
    """

    rbac_group_name: Optional[str] = None
    """
    Resolved RBAC group display name, alongside `rbac_group_id` when name resolution
    is available. Null if the group has been deleted or its name could not be
    resolved; `rbac_group_id` remains the stable key.
    """
