from __future__ import annotations

from typing import List, Union
from datetime import datetime
from typing_extensions import TypedDict

from ....anthropic_beta_param import AnthropicBetaParam
from ...memory_stores.beta_managed_agents_memory_view import BetaManagedAgentsMemoryView
from ...memory_stores.beta_managed_agents_memory_version_operation import BetaManagedAgentsMemoryVersionOperation

__all__ = ["BedrockMemoryVersionListParams"]


class BedrockMemoryVersionListParams(TypedDict, total=False):
    created_at_gte: Union[str, datetime]
    """Return versions created at or after this time (inclusive)."""

    created_at_lte: Union[str, datetime]
    """Return versions created at or before this time (inclusive)."""

    created_by_me: bool
    """When true, returns only versions that the caller wrote through the API.

    Default: false.
    """

    limit: int
    """The maximum number of versions to return per page, from 1 to 100.

    Defaults to 20. With `view=full`, a page holds at most 20 versions.
    """

    memory_id: str
    """Return only versions of the memory with this ID (`mem_...`).

    The filter follows renames and still works after the memory is deleted.
    """

    operation: BetaManagedAgentsMemoryVersionOperation
    """Return only versions that record this kind of change."""

    page: str
    """Opaque pagination cursor from a previous response."""

    session_id: str
    """Return only versions that an agent of the session with this ID wrote."""

    session_thread_id: str
    """Return only versions that the agent of the thread with this ID wrote."""

    tool_use_id: str
    """
    Return only the version that the tool call with this `agent.tool_use` event ID
    appended, if it appended one.
    """

    view: BetaManagedAgentsMemoryView
    """Whether a `memory` or `memory_version` in the response includes its `content`.

    Defaults to `full` on retrieve operations and to `basic` on list, create, and
    update operations.

    With `full`, list operations return at most 20 items per page.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
    header.
    """
