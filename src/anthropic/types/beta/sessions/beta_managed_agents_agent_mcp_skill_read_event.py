from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ...._models import BaseModel
from .beta_managed_agents_agent_tool_evaluation import BetaManagedAgentsAgentToolEvaluation
from .beta_managed_agents_agent_evaluated_permission import BetaManagedAgentsAgentEvaluatedPermission

__all__ = ["BetaManagedAgentsAgentMCPSkillReadEvent"]


class BetaManagedAgentsAgentMCPSkillReadEvent(BaseModel):
    """
    Event emitted when the agent asks to read one file of a skill from an MCP server.
    """

    id: str
    """Unique identifier for this event."""

    evaluated_permission: BetaManagedAgentsAgentEvaluatedPermission
    """The result of the permission check for this read.

    If the result is `ask`, the agent will wait for a `user.mcp_skill_confirmation`
    event.
    """

    evaluation: Optional[BetaManagedAgentsAgentToolEvaluation] = None
    """
    The permission policy or earlier confirmation that produced
    `evaluated_permission`. Null when the read was denied before any policy applied.
    """

    mcp_server_name: str
    """Name of the MCP server providing the skill."""

    path: str
    """Path of the file to read, relative to the directory that contains `SKILL.md`.

    The file can be `SKILL.md` itself or a supporting file.
    """

    processed_at: datetime
    """Timestamp when this event was processed."""

    session_thread_id: Optional[str] = None
    """
    The subagent's thread, when this event was cross-posted to the primary thread's
    stream to ask for confirmation. Null on a thread's own events.
    """

    skill_description: Optional[str] = None
    """Skill description provided by the MCP server.

    This field is null if the server hasn't listed the skill.
    """

    skill_name: Optional[str] = None
    """Skill name provided by the MCP server.

    Multiple skills can have the same name. This field is null if the server hasn't
    listed the skill.
    """

    skill_uri: str
    """URI of the skill's `SKILL.md`, which identifies the skill on its server."""

    skill_version: Optional[str] = None
    """Opaque value that changes when any file in the skill changes.

    The agent will only receive content from this version. This field is null if the
    version isn't known yet, such as when the MCP server hasn't listed the skill.
    """

    type: Literal["agent.mcp_skill_read"]
