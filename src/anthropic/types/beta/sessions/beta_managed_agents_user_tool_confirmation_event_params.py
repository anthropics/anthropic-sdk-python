from __future__ import annotations

from typing import Optional
from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaManagedAgentsUserToolConfirmationEventParams"]


class BetaManagedAgentsUserToolConfirmationEventParams(TypedDict, total=False):
    """Parameters for confirming or denying a tool execution request."""

    result: Required[Literal["allow", "deny"]]
    """The confirmation result: 'allow' or 'deny'."""

    tool_use_id: Required[str]
    """
    The id of the `agent.tool_use`, `agent.mcp_tool_use` or `agent.custom_tool_use`
    event this confirmation answers. That event has `evaluated_permission` `ask`.
    Answer as soon as it arrives. A `session.status_idle`
    [event's](https://platform.claude.com/docs/en/api/beta/sessions/events/list#beta_managed_agents_session_requires_action.event_ids)
    `stop_reason.event_ids` field can also list the id, but that event can come much
    later, or never.
    """

    type: Required[Literal["user.tool_confirmation"]]

    deny_message: Optional[str]
    """Optional message providing context for a 'deny' decision.

    Only allowed when result is 'deny'.
    """
