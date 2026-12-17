from __future__ import annotations

from typing import Union
from typing_extensions import TypeAlias

from .beta_managed_agents_mcp_skill_decision_deny_params import BetaManagedAgentsMCPSkillDecisionDenyParams
from .beta_managed_agents_mcp_skill_decision_allow_params import BetaManagedAgentsMCPSkillDecisionAllowParams

__all__ = ["BetaManagedAgentsMCPSkillDecisionParams"]

BetaManagedAgentsMCPSkillDecisionParams: TypeAlias = Union[
    BetaManagedAgentsMCPSkillDecisionAllowParams, BetaManagedAgentsMCPSkillDecisionDenyParams
]
"""
Allows or denies the agent's request to read an MCP skill when that request needs confirmation.
"""
