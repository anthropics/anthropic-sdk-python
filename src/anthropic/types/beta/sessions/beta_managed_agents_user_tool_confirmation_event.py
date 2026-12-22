from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsUserToolConfirmationEvent"]


class BetaManagedAgentsUserToolConfirmationEvent(BaseModel):
    """A tool confirmation event that approves or denies a pending tool execution."""

    id: str
    """Unique identifier for this event."""

    result: Literal["allow", "deny"]
    """The confirmation result: 'allow' or 'deny'."""

    tool_use_id: str
    """
    The id of the `agent.tool_use`, `agent.mcp_tool_use` or `agent.custom_tool_use`
    event this confirmation answers. That event has `evaluated_permission` `ask`. A
    `session.status_idle`
    [event's](https://platform.claude.com/docs/en/api/beta/sessions/events/list#beta_managed_agents_session_requires_action.event_ids)
    `stop_reason.event_ids` field can also list the id, but that event can come much
    later, or never.
    """

    type: Literal["user.tool_confirmation"]

    deny_message: Optional[str] = None
    """Optional message providing context for a 'deny' decision.

    Only allowed when result is 'deny'.
    """

    processed_at: Optional[datetime] = None
    """Timestamp when the confirmation was processed."""

    session_thread_id: Optional[str] = None
    """Set by the server to the subagent thread this confirmation was routed to.

    Omitted when it was routed to the primary thread.
    """
