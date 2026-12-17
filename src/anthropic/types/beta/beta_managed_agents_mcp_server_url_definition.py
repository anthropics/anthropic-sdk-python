from typing import Optional
from typing_extensions import Literal, Annotated

from ..._models import BaseModel, Sensitive
from .beta_managed_agents_mcp_skills import BetaManagedAgentsMCPSkills

__all__ = ["BetaManagedAgentsMCPServerURLDefinition"]


class BetaManagedAgentsMCPServerURLDefinition(BaseModel):
    """URL-based MCP server connection as returned in API responses."""

    name: str

    skills: Optional[BetaManagedAgentsMCPSkills] = None
    """Whether the agent can read this server's skills."""

    type: Literal["url"]

    url: Annotated[str, Sensitive()]
