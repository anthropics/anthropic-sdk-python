from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaWebhookUserProfileProgramStatusUpdatedEventData"]


class BetaWebhookUserProfileProgramStatusUpdatedEventData(BaseModel):
    id: str
    """
    Deprecated: Use the field named for the event's resource instead, such as
    `session_id` on a session event. ID of the resource named by the prefix of
    `type`.
    """

    organization_id: str

    type: Literal["user_profile.program_status_updated"]

    user_profile_id: str
    """ID of the user profile that triggered the event."""
