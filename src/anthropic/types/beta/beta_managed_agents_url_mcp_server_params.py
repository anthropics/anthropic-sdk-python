from __future__ import annotations

from typing import Optional
from typing_extensions import Literal, Required, TypedDict

from .beta_managed_agents_mcp_skills_params import BetaManagedAgentsMCPSkillsParams

__all__ = ["BetaManagedAgentsURLMCPServerParams"]


class BetaManagedAgentsURLMCPServerParams(TypedDict, total=False):
    """URL-based MCP server connection."""

    name: Required[str]
    """Unique name for this server, referenced by mcp_toolset configurations.

    1-255 characters.
    """

    type: Required[Literal["url"]]

    url: Required[str]
    """Endpoint URL for the MCP server."""

    skills: Optional[BetaManagedAgentsMCPSkillsParams]
    """Whether the agent can read this server's skills. Defaults to disabled."""
