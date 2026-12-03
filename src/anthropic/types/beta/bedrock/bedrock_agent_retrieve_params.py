from __future__ import annotations

from typing import List
from typing_extensions import TypedDict

from ...anthropic_beta_param import AnthropicBetaParam

__all__ = ["BedrockAgentRetrieveParams"]


class BedrockAgentRetrieveParams(TypedDict, total=False):
    version: int
    """Agent version.

    Omit for the most recent version. Must be at least 1 if specified.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
    header.
    """
