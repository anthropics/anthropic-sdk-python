from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ....._models import BaseModel
from ..beta_managed_agents_caller_identity import BetaManagedAgentsCallerIdentity
from .beta_managed_agents_bedrock_mcp_elicitation_response import BetaManagedAgentsBedrockMCPElicitationResponse

__all__ = ["BetaManagedAgentsBedrockUserMCPElicitationResponseEvent"]


class BetaManagedAgentsBedrockUserMCPElicitationResponseEvent(BaseModel):
    """An answer to an `agent.mcp_elicitation`, as the service returns it.

    The event list holds only the answer that the service applied. The response to your send-events request holds this event for every answer, even for an answer that the service did not apply.
    """

    id: str
    """Unique identifier for this event."""

    mcp_elicitation_id: str
    """The id of the `agent.mcp_elicitation` event that this answers."""

    processed_at: Optional[datetime] = None
    """Timestamp when the service applied the answer.

    Null until then, so it is always null in the response to your send-events
    request.
    """

    response: BetaManagedAgentsBedrockMCPElicitationResponse
    """The answer.

    More types can be added: if you read a type that you do not recognize, treat the
    elicitation as answered.
    """

    sent_by: Optional[BetaManagedAgentsCallerIdentity] = None
    """The caller that sent this event. Null when no sender was recorded."""

    session_thread_id: Optional[str] = None
    """The id of the child thread that waited.

    Null if the primary thread made the call. It can also be null in the response to
    your send-events request, for an answer that the service did not apply. This
    event is in the primary thread's stream.
    """

    type: Literal["user.mcp_elicitation_response"]
