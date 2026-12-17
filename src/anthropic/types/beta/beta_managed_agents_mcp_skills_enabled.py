from typing_extensions import Literal

from ..._models import BaseModel
from .beta_managed_agents_mcp_skills_default_config import BetaManagedAgentsMCPSkillsDefaultConfig

__all__ = ["BetaManagedAgentsMCPSkillsEnabled"]


class BetaManagedAgentsMCPSkillsEnabled(BaseModel):
    """The agent can read this server's skills."""

    default_config: BetaManagedAgentsMCPSkillsDefaultConfig
    """Default configuration for all skills from this server."""

    type: Literal["enabled"]
