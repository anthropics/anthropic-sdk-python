from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaWebhookDeploymentUnpausedEventData"]


class BetaWebhookDeploymentUnpausedEventData(BaseModel):
    id: str
    """
    Deprecated: Use the field named for the event's resource instead, such as
    `session_id` on a session event. ID of the resource named by the prefix of
    `type`.
    """

    deployment_id: str
    """ID of the deployment that triggered the event."""

    organization_id: str

    type: Literal["deployment.unpaused"]

    workspace_id: str
