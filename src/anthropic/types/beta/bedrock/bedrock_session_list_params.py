from __future__ import annotations

from typing import List, Union
from datetime import datetime
from typing_extensions import Literal, TypedDict

from ...anthropic_beta_param import AnthropicBetaParam

__all__ = ["BedrockSessionListParams"]


class BedrockSessionListParams(TypedDict, total=False):
    agent_id: str
    """Filter sessions created with this agent ID."""

    agent_version: int
    """Filter by agent version. Only applies when `agent_id` is also set."""

    created_at_gt: Union[str, datetime]
    """Return sessions created after this time (exclusive)."""

    created_at_gte: Union[str, datetime]
    """Return sessions created at or after this time (inclusive)."""

    created_at_lt: Union[str, datetime]
    """Return sessions created before this time (exclusive)."""

    created_at_lte: Union[str, datetime]
    """Return sessions created at or before this time (inclusive)."""

    created_by_me: bool
    """When true, returns only sessions that the caller created. Default: false."""

    include_archived: bool
    """When true, includes archived sessions. Default: false (exclude archived)."""

    limit: int
    """Maximum results per page. Default 100, maximum 100."""

    memory_store_id: str
    """
    Filter sessions whose resources contain a `memory_store` with this memory store
    ID.
    """

    order: Literal["asc", "desc"]
    """Sort direction for results, ordered by `created_at`.

    Defaults to `desc` (newest first).
    """

    page: str
    """Opaque pagination cursor from a previous response."""

    statuses: List[Literal["rescheduling", "running", "idle", "terminated"]]
    """Filter by session status.

    Repeat the parameter to match any of multiple statuses.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
    header.
    """
