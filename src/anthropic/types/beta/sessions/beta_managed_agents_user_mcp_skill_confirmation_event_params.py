from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

from .beta_managed_agents_mcp_skill_decision_params import BetaManagedAgentsMCPSkillDecisionParams

__all__ = ["BetaManagedAgentsUserMCPSkillConfirmationEventParams"]


class BetaManagedAgentsUserMCPSkillConfirmationEventParams(TypedDict, total=False):
    """Parameters for approving or denying a pending request to read a skill.

    If that request has a `skill_version`, the approval covers every file in that version for this session. The approval expires if the MCP server is removed or its `url` or `skills` field changes. It can also expire once the session has many newer approvals.
    """

    decision: Required[BetaManagedAgentsMCPSkillDecisionParams]
    """Whether to allow or deny the read."""

    mcp_skill_read_id: Required[str]
    """The id of the `agent.mcp_skill_read` event this confirmation answers.

    That event has `evaluated_permission` `ask`.
    """

    type: Required[Literal["user.mcp_skill_confirmation"]]
