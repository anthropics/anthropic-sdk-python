from typing import Union
from typing_extensions import Annotated, TypeAlias

from ..._models import UnionDiscriminator
from .beta_managed_agents_mcp_skills_enabled import BetaManagedAgentsMCPSkillsEnabled
from .beta_managed_agents_mcp_skills_disabled import BetaManagedAgentsMCPSkillsDisabled

__all__ = ["BetaManagedAgentsMCPSkills"]

BetaManagedAgentsMCPSkills: TypeAlias = Annotated[
    Union[BetaManagedAgentsMCPSkillsEnabled, BetaManagedAgentsMCPSkillsDisabled], UnionDiscriminator("type")
]
"""Whether the agent can read an MCP server's skills."""
