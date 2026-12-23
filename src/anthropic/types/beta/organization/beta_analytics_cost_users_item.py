from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ...._models import BaseModel
from .beta_analytics_cost_type import BetaAnalyticsCostType
from .beta_analytics_token_type import BetaAnalyticsTokenType
from .beta_analytics_user_actor import BetaAnalyticsUserActor
from .beta_analytics_context_window import BetaAnalyticsContextWindow
from .beta_analytics_claude_tag_category import BetaAnalyticsClaudeTagCategory

__all__ = ["BetaAnalyticsCostUsersItem"]


class BetaAnalyticsCostUsersItem(BaseModel):
    actor: BetaAnalyticsUserActor
    """The user this row's usage or cost is attributed to. Always a `user_actor`."""

    amount: str
    """Amount (post-discount, pre-credit) in fractional cents (minor units)."""

    claude_tag_category: Optional[BetaAnalyticsClaudeTagCategory] = None
    """
    Claude Tag (Claude in Slack) spend category: `engaged` (a person addressed
    Claude in a channel or thread), `proactive` (Claude responded without being
    addressed), `scheduled` (a scheduled routine ran), `monitoring` (Claude watching
    a channel it was asked to monitor), or `dm` (direct messages with Claude).
    Populated only when `claude_tag_category` is in `group_by[]`; null for usage
    that is not Claude Tag. New categories may be added over time.
    """

    claude_tag_user_id: Optional[str] = None
    """
    Slack user ID (for example `U0123ABCDEF`) of the member the Claude Tag (Claude
    in Slack) usage is attributed to, not a claude.ai user ID. Populated only when
    `claude_tag_user_id` is in `group_by[]`; null for usage that is not Claude Tag
    and for Claude Tag usage that is not attributed to a single user (for example
    `monitoring`, and `proactive` usage Claude initiated), so per-user rows can sum
    to less than the Claude Tag total. Cannot be combined with
    `group_by[]=rbac_group_id` or the `rbac_group_ids[]` filter.
    """

    context_window: Optional[BetaAnalyticsContextWindow] = None
    """Context-window pricing tier of the usage or cost.

    Null unless `context_window` is in `group_by[]`; it can also be null on grouped
    rows with no context-window tier, such as code execution.
    """

    cost_type: Optional[BetaAnalyticsCostType] = None
    """Cost component breakdown; null when returning the combined total."""

    currency: str
    """Currency code for the cost amount. Currently always `"USD"`."""

    ending_at: Optional[datetime] = None
    """
    End of the row's UTC time bucket (exclusive), as an RFC 3339 timestamp; equal to
    `starting_at` plus one `bucket_width`. Null unless `bucket_width` is set.
    """

    inference_geo: Optional[Literal["global", "us"]] = None
    """Inference region of the usage or cost.

    Null unless `inference_geo` is in `group_by[]`; it can also be null on grouped
    rows where the region is not set (the rows that `inference_geos[]=not_available`
    matches).
    """

    list_amount: str
    """List-price amount (pre-discount) in fractional cents."""

    model: Optional[str] = None
    """
    Model that produced the usage or cost, as a model name in the form the
    `models[]` filter accepts (for example, `claude-opus-5-5`). Null unless `model`
    is in `group_by[]`; it can also be null on grouped rows whose usage or cost is
    not attributed to a specific model, such as code execution or some flat fees.
    """

    product: Optional[str] = None
    """Product surface that produced the usage or cost.

    Null unless product is in `group_by[]`; it can also be null on grouped rows
    whose usage cannot be attributed to a known surface. Values include `chat`,
    `claude_code`, `cowork`, `office_agent`, `claude_in_chrome`, `claude_design`,
    `claude-tag`, `chat_cowork_unified`, `claude_meetings`, and `science`.
    `claude-tag` is Claude Tag, the Claude product in Slack. `chat_cowork_unified`
    is Chat and Cowork unified, Cowork's features inside claude.ai chat: chat and
    Cowork usage by a member who has it turned on is reported under this value
    instead of `chat` or `cowork`. It is accepted as a filter only where Chat and
    Cowork unified is available. `claude_meetings` is work that Claude Meetings runs
    for the organization rather than for a user account. Some of that work is
    reported under `claude_code` instead, including work from before the
    organization's reports began to show `claude_meetings`. Other Claude Meetings
    usage, such as Claude using a member's connectors in a meeting, is reported as a
    member's own usage and not under `claude_meetings`. `science` is Claude Science.
    Use of the Claude Science plugin in chat and Cowork can be reported under
    `chat`, `cowork`, or `chat_cowork_unified` instead. `cc_security_autopatch` is
    work that Claude Security runs for the organization. Some unattributed usage is
    reported as "other".
    """

    rbac_group_id: Optional[str] = None
    """
    RBAC group (team) the usage is attributed to, in the public tagged
    `rbac_group_...` spelling — the same spelling the activity resources use for
    this key, so the same team has one id across resources and it round-trips as an
    `rbac_group_ids[]` filter value. Populated only when `rbac_group_id` is in
    `group_by[]`. Any-membership semantics: a user in several groups contributes
    their full usage to each of those groups' rows, so the named-group rows overlap
    and their sum can exceed the org total. A null value is the single unassigned
    row: users in no group on that (UTC) day. For the true org total, run the same
    query without `group_by[]`.
    """

    requests: Optional[int] = None
    """Number of API requests in this row's scope.

    Null when `group_by` includes `cost_type` or `token_type` (the count has no
    per-component attribution; read it from the ungrouped response). For sandbox /
    code-execution events, this counts execution spans rather than HTTP requests
    (these rows surface with `product: null`).
    """

    slack_channel_id: Optional[str] = None
    """Slack channel the usage originated from.

    Populated only when `slack_channel_id` is in `group_by[]`; null for usage
    outside Slack, for some Claude Tag usage that has no channel recorded, and for
    usage recorded before channel attribution was enabled.
    """

    speed: Optional[Literal["fast", "standard"]] = None
    """Inference speed mode of the usage or cost: `fast` or `standard`.

    Null unless `speed` is in `group_by[]`.
    """

    starting_at: Optional[datetime] = None
    """Start of the row's UTC time bucket (inclusive), as an RFC 3339 timestamp.

    Null unless `bucket_width` is set; without `bucket_width`, each row aggregates
    the requested range with `starting_at` and `ending_at` each rounded down to the
    hour.
    """

    token_type: Optional[BetaAnalyticsTokenType] = None
    """Token type when `cost_type` is `tokens`; null otherwise."""
