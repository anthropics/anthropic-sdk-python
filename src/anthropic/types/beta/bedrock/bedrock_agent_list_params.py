from __future__ import annotations

from typing import List, Union
from datetime import datetime
from typing_extensions import TypedDict

from ...anthropic_beta_param import AnthropicBetaParam

__all__ = ["BedrockAgentListParams"]


class BedrockAgentListParams(TypedDict, total=False):
    created_at_gte: Union[str, datetime]
    """Return agents created at or after this time (inclusive)."""

    created_at_lte: Union[str, datetime]
    """Return agents created at or before this time (inclusive)."""

    include_archived: bool
    """Include archived agents in results. Defaults to false."""

    limit: int
    """Maximum results per page. Default 20, maximum 100."""

    page: str
    """Opaque pagination cursor from a previous response."""

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
    header.
    """
