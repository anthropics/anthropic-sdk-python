from typing import List, Optional
from datetime import datetime
from typing_extensions import Literal

from ...._models import BaseModel
from .beta_managed_agents_caller_identity import BetaManagedAgentsCallerIdentity
from ..beta_managed_agents_system_content_block import BetaManagedAgentsSystemContentBlock

__all__ = ["BetaManagedAgentsBedrockSystemMessageEvent"]


class BetaManagedAgentsBedrockSystemMessageEvent(BaseModel):
    """A mid-conversation system message event.

    Carries system-role content that is appended to the session as a `role: "system"` turn.
    """

    id: str
    """Unique identifier for this event."""

    content: List[BetaManagedAgentsSystemContentBlock]
    """System content blocks. Text-only."""

    sent_by: Optional[BetaManagedAgentsCallerIdentity] = None
    """The caller that sent this event. Null when no sender was recorded."""

    type: Literal["system.message"]

    processed_at: Optional[datetime] = None
    """Timestamp when this system message was processed.

    Omitted while the event is queued.
    """
