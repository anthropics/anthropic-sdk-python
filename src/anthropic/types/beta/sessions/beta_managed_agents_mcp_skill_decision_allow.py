from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsMCPSkillDecisionAllow"]


class BetaManagedAgentsMCPSkillDecisionAllow(BaseModel):
    """The client allowed the agent to read the MCP skill."""

    type: Literal["allow"]
