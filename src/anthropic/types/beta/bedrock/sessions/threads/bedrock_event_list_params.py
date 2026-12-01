from __future__ import annotations

from typing import List
from typing_extensions import Required, TypedDict

from .....anthropic_beta_param import AnthropicBetaParam

__all__ = ["BedrockEventListParams"]


class BedrockEventListParams(TypedDict, total=False):
    session_id: Required[str]
    """Unique identifier of the session the thread belongs to."""

    limit: int
    """Maximum results per page. Default 1000, maximum 1000."""

    page: str
    """Opaque pagination cursor from a previous response's `next_page`. Forward-only."""

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
    header.
    """
