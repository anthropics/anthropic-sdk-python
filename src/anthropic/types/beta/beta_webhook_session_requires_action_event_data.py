from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaWebhookSessionRequiresActionEventData"]


class BetaWebhookSessionRequiresActionEventData(BaseModel):
    id: str
    """
    Deprecated: Use the field named for the event's resource instead, such as
    `session_id` on a session event. ID of the resource named by the prefix of
    `type`.
    """

    organization_id: str

    session_id: str
    """ID of the session that triggered the event."""

    type: Literal["session.requires_action"]

    workspace_id: str
