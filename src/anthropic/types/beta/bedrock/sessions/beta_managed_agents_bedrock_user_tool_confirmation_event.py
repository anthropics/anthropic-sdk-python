from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ....._models import BaseModel
from ..beta_managed_agents_caller_identity import BetaManagedAgentsCallerIdentity

__all__ = ["BetaManagedAgentsBedrockUserToolConfirmationEvent"]


class BetaManagedAgentsBedrockUserToolConfirmationEvent(BaseModel):
    """A tool confirmation event that approves or denies a pending tool execution."""

    id: str
    """Unique identifier for this event."""

    result: Literal["allow", "deny"]
    """The confirmation result: 'allow' or 'deny'."""

    sent_by: Optional[BetaManagedAgentsCallerIdentity] = None
    """The caller that sent this event. Null when no sender was recorded."""

    tool_use_id: str
    """
    The id of the `agent.tool_use` or `agent.mcp_tool_use` event this result
    corresponds to, which can be found in the last `session.status_idle` event's
    `stop_reason.event_ids` field.
    """

    type: Literal["user.tool_confirmation"]

    deny_message: Optional[str] = None
    """Message providing context for a 'deny' decision."""

    processed_at: Optional[datetime] = None
    """Timestamp when the confirmation was processed.

    Omitted while the event is queued.
    """

    session_thread_id: Optional[str] = None
    """Set by the server to the subagent thread this confirmation was routed to.

    Omitted when it was routed to the primary thread.
    """
