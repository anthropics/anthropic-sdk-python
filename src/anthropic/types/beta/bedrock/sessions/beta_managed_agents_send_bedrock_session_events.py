from typing import List

from ....._models import BaseModel
from .beta_managed_agents_bedrock_input_event import BetaManagedAgentsBedrockInputEvent

__all__ = ["BetaManagedAgentsSendBedrockSessionEvents"]


class BetaManagedAgentsSendBedrockSessionEvents(BaseModel):
    """Events that were successfully sent to the session."""

    data: List[BetaManagedAgentsBedrockInputEvent]
    """Sent events"""
