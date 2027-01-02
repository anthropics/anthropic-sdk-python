from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaWebhookDeploymentCreatedEventData"]


class BetaWebhookDeploymentCreatedEventData(BaseModel):
    id: str
    """
    Deprecated: Use the field named for the event's resource instead, such as
    `session_id` on a session event. ID of the resource named by the prefix of
    `type`.
    """

    deployment_id: str
    """ID of the deployment that triggered the event."""

    organization_id: str

    type: Literal["deployment.created"]

    workspace_id: str
