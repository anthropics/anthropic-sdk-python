from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ..._models import BaseModel
from .beta_user_profile_enforcement_action_reason import BetaUserProfileEnforcementActionReason
from .beta_user_profile_enforcement_action_next_step import BetaUserProfileEnforcementActionNextStep

__all__ = ["BetaUserProfileEnforcementActionBan"]


class BetaUserProfileEnforcementActionBan(BaseModel):
    """
    Anthropic has stopped serving the end user where the ban applies and does not plan to serve them there again.
    """

    id: str
    """The action's ID (`enac_...`), stable while the action is open."""

    action: Optional[BetaUserProfileEnforcementActionNextStep] = None
    """Always `null`: the end user cannot clear a ban."""

    expires_at: Optional[datetime] = None
    """Always `null`: a ban has no end date."""

    opened_at: datetime
    """When Anthropic opened the action, in RFC 3339 format."""

    reason: BetaUserProfileEnforcementActionReason
    """
    Why Anthropic placed the limit: `unsupported_region`, `fraud_or_abuse`,
    `high_harm`, `usage_policy_violation`, `account_compromise` or `unspecified`.
    """

    type: Literal["ban"]
