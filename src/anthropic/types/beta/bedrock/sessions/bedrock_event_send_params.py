from __future__ import annotations

from typing import List, Iterable
from typing_extensions import Required, TypedDict

from ....anthropic_beta_param import AnthropicBetaParam
from .beta_managed_agents_bedrock_event_params import BetaManagedAgentsBedrockEventParams

__all__ = ["BedrockEventSendParams"]


class BedrockEventSendParams(TypedDict, total=False):
    events: Required[Iterable[BetaManagedAgentsBedrockEventParams]]
    """Events to send to the `session`, applied in order. Maximum 1000 events."""

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
    header.
    """
