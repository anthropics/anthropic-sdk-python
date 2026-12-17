from __future__ import annotations

from typing import Optional
from typing_extensions import Literal, Required, TypedDict

from .beta_managed_agents_mcp_skills_default_config_params import BetaManagedAgentsMCPSkillsDefaultConfigParams

__all__ = ["BetaManagedAgentsMCPSkillsEnabledParams"]


class BetaManagedAgentsMCPSkillsEnabledParams(TypedDict, total=False):
    """The agent can read this server's skills."""

    type: Required[Literal["enabled"]]

    default_config: Optional[BetaManagedAgentsMCPSkillsDefaultConfigParams]
    """Default configuration for all skills from this server."""
