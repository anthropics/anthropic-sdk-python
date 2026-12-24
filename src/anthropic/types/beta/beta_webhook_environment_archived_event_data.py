from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaWebhookEnvironmentArchivedEventData"]


class BetaWebhookEnvironmentArchivedEventData(BaseModel):
    id: str
    """
    Deprecated: Use the field named for the event's resource instead, such as
    `session_id` on a session event. ID of the resource named by the prefix of
    `type`.
    """

    environment_id: str
    """ID of the environment that triggered the event."""

    organization_id: str

    type: Literal["environment.archived"]

    workspace_id: str
