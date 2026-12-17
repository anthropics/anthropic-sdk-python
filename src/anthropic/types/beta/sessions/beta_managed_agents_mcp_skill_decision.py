from typing import Union
from typing_extensions import Annotated, TypeAlias

from ...._models import UnionDiscriminator
from .beta_managed_agents_mcp_skill_decision_deny import BetaManagedAgentsMCPSkillDecisionDeny
from .beta_managed_agents_mcp_skill_decision_allow import BetaManagedAgentsMCPSkillDecisionAllow

__all__ = ["BetaManagedAgentsMCPSkillDecision"]

BetaManagedAgentsMCPSkillDecision: TypeAlias = Annotated[
    Union[BetaManagedAgentsMCPSkillDecisionAllow, BetaManagedAgentsMCPSkillDecisionDeny], UnionDiscriminator("type")
]
"""
The client's decision to allow or deny the agent's request to read an MCP skill.
"""
