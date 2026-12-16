from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaWebhookSessionThreadTerminatedEventData"]


class BetaWebhookSessionThreadTerminatedEventData(BaseModel):
    id: str
    """
    Deprecated: Use the field named for the event's resource instead, such as
    `session_id` on a session event. ID of the resource named by the prefix of
    `type`.
    """

    organization_id: str

    session_id: str
    """ID of the session that triggered the event."""

    session_thread_id: str
    """ID of the session thread this event refers to."""

    type: Literal["session.thread_terminated"]

    workspace_id: str
