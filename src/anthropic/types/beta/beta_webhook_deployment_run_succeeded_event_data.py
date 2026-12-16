from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaWebhookDeploymentRunSucceededEventData"]


class BetaWebhookDeploymentRunSucceededEventData(BaseModel):
    id: str
    """
    Deprecated: Use the field named for the event's resource instead, such as
    `session_id` on a session event. ID of the resource named by the prefix of
    `type`.
    """

    deployment_run_id: str
    """ID of the deployment run that triggered the event."""

    organization_id: str

    type: Literal["deployment_run.succeeded"]

    workspace_id: str
