from ..._models import BaseModel
from .beta_managed_agents_mcp_skill_permission_policy import BetaManagedAgentsMCPSkillPermissionPolicy

__all__ = ["BetaManagedAgentsMCPSkillsDefaultConfig"]


class BetaManagedAgentsMCPSkillsDefaultConfig(BaseModel):
    """Resolved default configuration for all skills from an MCP server."""

    permission_policy: BetaManagedAgentsMCPSkillPermissionPolicy
    """Permission policy for reading a skill."""
