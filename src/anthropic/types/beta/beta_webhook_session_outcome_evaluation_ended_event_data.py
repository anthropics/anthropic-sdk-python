from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaWebhookSessionOutcomeEvaluationEndedEventData"]


class BetaWebhookSessionOutcomeEvaluationEndedEventData(BaseModel):
    id: str
    """
    Deprecated: Use the field named for the event's resource instead, such as
    `session_id` on a session event. ID of the resource named by the prefix of
    `type`.
    """

    organization_id: str

    session_id: str
    """ID of the session that triggered the event."""

    type: Literal["session.outcome_evaluation_ended"]

    workspace_id: str
