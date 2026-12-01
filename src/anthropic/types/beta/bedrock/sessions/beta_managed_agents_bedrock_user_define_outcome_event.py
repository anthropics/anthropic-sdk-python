from typing import Union, Optional
from datetime import datetime
from typing_extensions import Literal, Annotated, TypeAlias

from ....._models import BaseModel, UnionDiscriminator
from ..beta_managed_agents_caller_identity import BetaManagedAgentsCallerIdentity
from ...sessions.beta_managed_agents_file_rubric import BetaManagedAgentsFileRubric
from ...sessions.beta_managed_agents_text_rubric import BetaManagedAgentsTextRubric

__all__ = ["BetaManagedAgentsBedrockUserDefineOutcomeEvent", "Rubric"]

Rubric: TypeAlias = Annotated[
    Union[BetaManagedAgentsFileRubric, BetaManagedAgentsTextRubric], UnionDiscriminator("type")
]
"""How to grade the outcome."""


class BetaManagedAgentsBedrockUserDefineOutcomeEvent(BaseModel):
    """A stored `user.define_outcome` event.

    It holds the server-generated `outcome_id` that the `span.outcome_evaluation_*` events reference. Amazon Bedrock does not support outcomes: a request that sends this event fails with a 400 error. When the error has details, `error.details.error_code` is `feature_unsupported_on_platform`.
    """

    id: str
    """Unique identifier for this event."""

    description: str
    """What the agent should produce. Copied from the input event."""

    max_iterations: Optional[int] = None
    """Evaluate-then-revise cycles before giving up.

    Null when the input event set none.
    """

    outcome_id: str
    """Server-generated `outc_` ID for this outcome.

    Referenced by `span.outcome_evaluation_*` events and the session's
    `outcome_evaluations` list.
    """

    processed_at: datetime
    """
    The arrival time while the outcome waits, then the time the server processed the
    event.
    """

    rubric: Rubric
    """How to grade the outcome."""

    sent_by: Optional[BetaManagedAgentsCallerIdentity] = None
    """The caller that sent this event. Null when no sender was recorded."""

    type: Literal["user.define_outcome"]
