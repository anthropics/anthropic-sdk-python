from typing import Dict, Optional
from datetime import datetime
from typing_extensions import Literal

from ...._models import BaseModel
from ..beta_managed_agents_budget_limit import BetaManagedAgentsBudgetLimit
from .beta_managed_agents_caller_identity import BetaManagedAgentsCallerIdentity
from .beta_managed_agents_bedrock_session_agent import BetaManagedAgentsBedrockSessionAgent

__all__ = ["BetaManagedAgentsBedrockSessionUpdatedEvent"]


class BetaManagedAgentsBedrockSessionUpdatedEvent(BaseModel):
    """Emitted when a session update changed at least one field.

    The new configuration applies from the next turn.
    """

    id: str
    """Unique identifier for this event."""

    processed_at: datetime
    """Timestamp when the update was applied."""

    sent_by: Optional[BetaManagedAgentsCallerIdentity] = None
    """The caller that made the update. Null when none was recorded."""

    type: Literal["session.updated"]

    agent: Optional[BetaManagedAgentsBedrockSessionAgent] = None
    """The session's effective agent configuration after the update.

    Present only when the update changed `agent` (tools or mcp_servers); when
    present it is the full materialised snapshot, not a diff.
    """

    budget: Optional[BetaManagedAgentsBudgetLimit] = None
    """
    The session's budget after the update: the new budget when set or replaced, or
    null when the update removed it. Present only when the update changed the
    budget.
    """

    metadata: Optional[Dict[str, str]] = None
    """The session's full metadata after the update, when this field has entries.

    If the field is absent or `{}`, the metadata did not change or was cleared. To
    get the metadata, read the session.
    """

    title: Optional[str] = None
    """The session's new title. Present only when the update changed it."""
