from typing import Optional
from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsMCPSkillDecisionDeny"]


class BetaManagedAgentsMCPSkillDecisionDeny(BaseModel):
    """The client denied the agent's request to read the MCP skill."""

    message: Optional[str] = None
    """Why the read was denied. Null if no message was sent."""

    type: Literal["deny"]
