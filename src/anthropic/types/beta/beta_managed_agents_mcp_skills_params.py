from __future__ import annotations

from typing import Union
from typing_extensions import TypeAlias

from .beta_managed_agents_mcp_skills_enabled_params import BetaManagedAgentsMCPSkillsEnabledParams
from .beta_managed_agents_mcp_skills_disabled_params import BetaManagedAgentsMCPSkillsDisabledParams

__all__ = ["BetaManagedAgentsMCPSkillsParams"]

BetaManagedAgentsMCPSkillsParams: TypeAlias = Union[
    BetaManagedAgentsMCPSkillsEnabledParams, BetaManagedAgentsMCPSkillsDisabledParams
]
"""Whether the agent can read an MCP server's skills."""
