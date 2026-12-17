from __future__ import annotations

from typing import Optional
from typing_extensions import TypedDict

from .beta_managed_agents_mcp_skill_permission_policy_param import BetaManagedAgentsMCPSkillPermissionPolicyParam

__all__ = ["BetaManagedAgentsMCPSkillsDefaultConfigParams"]


class BetaManagedAgentsMCPSkillsDefaultConfigParams(TypedDict, total=False):
    """Default configuration for all skills from an MCP server."""

    permission_policy: Optional[BetaManagedAgentsMCPSkillPermissionPolicyParam]
    """Permission policy for reading a skill. Defaults to `ask_once`."""
