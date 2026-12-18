from __future__ import annotations

from typing import List
from typing_extensions import TypedDict

from ....anthropic_beta_param import AnthropicBetaParam

__all__ = ["BedrockThreadListParams"]


class BedrockThreadListParams(TypedDict, total=False):
    limit: int
    """Maximum results per page, from 1 to 1000.

    The default is not fixed, so send this field if you need a known page size.
    """

    page: str
    """Opaque pagination cursor from a previous response's `next_page`. Forward-only."""

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
    header.
    """
