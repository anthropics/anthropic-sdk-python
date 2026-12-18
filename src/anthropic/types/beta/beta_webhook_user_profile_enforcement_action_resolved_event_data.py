from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaWebhookUserProfileEnforcementActionResolvedEventData"]


class BetaWebhookUserProfileEnforcementActionResolvedEventData(BaseModel):
    id: str
    """
    Deprecated: Use the field named for the event's resource instead, such as
    `session_id` on a session event. ID of the resource named by the prefix of
    `type`.
    """

    enforcement_action_id: str
    """ID (`enac_...`) of the enforcement action that was opened or resolved."""

    organization_id: str

    type: Literal["user_profile.enforcement_action_resolved"]

    user_profile_id: str
    """ID of the user profile the enforcement action is on."""
