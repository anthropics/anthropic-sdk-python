from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsAgentToolEvaluationPreviouslyConfirmed"]


class BetaManagedAgentsAgentToolEvaluationPreviouslyConfirmed(BaseModel):
    """The client already approved this version of the MCP skill in this session.

    The agent can read the skill, and evaluated_permission is "allow".
    """

    confirmation_id: str
    """The id of the `user.mcp_skill_confirmation` event that gave the approval."""

    type: Literal["previously_confirmed"]
