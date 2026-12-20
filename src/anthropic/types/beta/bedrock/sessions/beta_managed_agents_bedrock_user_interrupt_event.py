from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ....._models import BaseModel
from ..beta_managed_agents_caller_identity import BetaManagedAgentsCallerIdentity

__all__ = ["BetaManagedAgentsBedrockUserInterruptEvent"]


class BetaManagedAgentsBedrockUserInterruptEvent(BaseModel):
    """An interrupt event that pauses agent execution and returns control to the user."""

    id: str
    """Unique identifier for this event."""

    sent_by: Optional[BetaManagedAgentsCallerIdentity] = None
    """The caller that sent this event. Null when no sender was recorded."""

    type: Literal["user.interrupt"]

    processed_at: Optional[datetime] = None
    """Timestamp when the interrupt was processed. Omitted while the event is queued."""

    session_thread_id: Optional[str] = None
    """
    If absent, interrupts every non-archived thread in a multiagent session (or the
    primary alone in a single-agent session). If present, interrupts only the named
    thread.
    """
