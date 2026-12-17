from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ...._models import BaseModel
from .beta_managed_agents_mcp_skill_decision import BetaManagedAgentsMCPSkillDecision

__all__ = ["BetaManagedAgentsUserMCPSkillConfirmationEvent"]


class BetaManagedAgentsUserMCPSkillConfirmationEvent(BaseModel):
    """
    An event that approves or denies the agent's pending request to read a skill from an MCP server.
    """

    id: str
    """Unique identifier for this event."""

    decision: BetaManagedAgentsMCPSkillDecision
    """Whether the read was allowed or denied."""

    mcp_skill_read_id: str
    """The id of the `agent.mcp_skill_read` event this confirmation answers.

    That event has `evaluated_permission` `ask`.
    """

    processed_at: Optional[datetime] = None
    """Timestamp when the confirmation was processed. Null while it is queued."""

    session_thread_id: Optional[str] = None
    """The subagent thread this confirmation was routed to.

    Null when it was routed to the primary thread.
    """

    type: Literal["user.mcp_skill_confirmation"]
