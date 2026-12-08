from typing import Optional
from datetime import datetime

from ...._models import BaseModel
from .beta_analytics_project_creator_actor import BetaAnalyticsProjectCreatorActor
from .beta_analytics_session_project_status import BetaAnalyticsSessionProjectStatus

__all__ = ["BetaAnalyticsSessionProjectActivity"]


class BetaAnalyticsSessionProjectActivity(BaseModel):
    """
    Per-project activity data for a given day, for projects in the new
    projects experience.
    """

    attributed_list_price: Optional[str] = None
    """
    List-price (rate-card) value of the requests sessions made in this project, as a
    decimal string in the minor unit of `currency`. Undiscounted, and it does not
    tie to billed spend. Null under the same conditions as
    `estimated_overage_spend`.
    """

    created_at: Optional[datetime] = None
    """Project creation timestamp in RFC 3339 format.

    Null if no creation was recorded.
    """

    created_by: Optional[BetaAnalyticsProjectCreatorActor] = None
    """User who created the project.

    Null if no creation was recorded, or if the creator's account no longer exists.
    """

    currency: Optional[str] = None
    """
    Currency for this row's monetary fields (`estimated_overage_spend` and
    `attributed_list_price`), as an uppercase ISO-4217 code. Always "USD" when
    either amount is populated; null whenever both amounts are null.
    """

    distinct_session_count: Optional[int] = None
    """
    Number of sessions (the project chat or a thread) that made at least one request
    to Claude. A failed or cancelled request counts only if its list price is above
    zero. Null on aggregated rows where a distinct count cannot be computed.
    """

    distinct_user_count: int
    """
    Number of distinct users with activity in the project on the requested day, or,
    in date-range mode, over the requested window — recomputed as an exact distinct
    count over the window's per-member daily rows, never a sum of per-day values. A
    user has activity if they sent a message, or if a session or routine they
    started made a request to Claude. A failed or cancelled request counts only if
    its list price is above zero.
    """

    estimated_overage_spend: Optional[str] = None
    """
    Estimated overage spend attributed to this project, as a decimal string in the
    minor unit of `currency` (cents for USD): an allocation of each member's daily
    post-discount, pre-credit metered overage spend on each product these sessions
    billed under, across that member's projects, in proportion to the list price of
    the requests their sessions made in each. Usage outside a project is not
    represented. An estimate, not a billing number. Null when spend reporting is not
    enabled for this organization or spend data is temporarily unavailable.
    Date-range rollup mode returns the window's sum.
    """

    message_count: int
    """Number of messages users sent in the project on the requested day"""

    project_id: str
    """Tagged project identifier (e.g. `chan_...`)"""

    project_name: Optional[str] = None
    """Name a member gave the project.

    Null when there is no name to show: the project has no name, is private, is
    deleted, or cannot be resolved.
    """

    project_status: Optional[BetaAnalyticsSessionProjectStatus] = None
    """State of the project now, not on the requested day.

    `active` or `archived`, or null when the project is deleted or cannot be
    resolved. More values may be added.
    """

    product: Optional[str] = None
    """
    Product the project's usage bills under for its whole life, set when the project
    is created: `claude_code` or `chat_cowork_unified` (Chat and Cowork unified).
    Omitted when the product is not known. More values may be added. Not a
    `group_by[]` or `filter[]` dimension here.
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

    user_id: Optional[str] = None
    """Tagged user identifier (e.g.

    `user_...`). Present only when the request grouped by `user_id`.
    """
