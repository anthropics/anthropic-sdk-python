from __future__ import annotations

from typing import List, Union
from datetime import datetime
from typing_extensions import TypedDict

from ...anthropic_beta_param import AnthropicBetaParam

__all__ = ["BedrockMemoryStoreListParams"]


class BedrockMemoryStoreListParams(TypedDict, total=False):
    created_at_gte: Union[str, datetime]
    """Return only memory stores created at or after this time (inclusive)."""

    created_at_lte: Union[str, datetime]
    """Return only memory stores created at or before this time."""

    created_by_me: bool
    """When true, returns only memory stores that the caller created. Default: false."""

    include_archived: bool
    """Include archived stores in results. Defaults to false."""

    limit: int
    """Maximum number of stores to return per page. Default 20, maximum 100."""

    page: str
    """Opaque pagination cursor from a previous response.

    It doesn't carry filters: resend them with every request.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
    header.
    """
