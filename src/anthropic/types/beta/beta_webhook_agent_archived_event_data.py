from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaWebhookAgentArchivedEventData"]


class BetaWebhookAgentArchivedEventData(BaseModel):
    id: str
    """
    Deprecated: Use the field named for the event's resource instead, such as
    `session_id` on a session event. ID of the resource named by the prefix of
    `type`.
    """

    agent_id: str
    """ID of the agent that triggered the event."""

    organization_id: str

    type: Literal["agent.archived"]

    workspace_id: str
