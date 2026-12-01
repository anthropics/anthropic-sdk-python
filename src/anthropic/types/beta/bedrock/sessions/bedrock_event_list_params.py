from __future__ import annotations

from typing import List, Union
from datetime import datetime
from typing_extensions import Literal, TypedDict

from ....anthropic_beta_param import AnthropicBetaParam
from .beta_managed_agents_bedrock_session_event_type import BetaManagedAgentsBedrockSessionEventType

__all__ = ["BedrockEventListParams"]


class BedrockEventListParams(TypedDict, total=False):
    created_at_gt: Union[str, datetime]
    """Return events created after this time (exclusive).

    Compared against the event's `processed_at` value.
    """

    created_at_gte: Union[str, datetime]
    """Return events created at or after this time (inclusive).

    Compared against the event's `processed_at` value.
    """

    created_at_lt: Union[str, datetime]
    """Return events created before this time (exclusive).

    Compared against the event's `processed_at` value.
    """

    created_at_lte: Union[str, datetime]
    """Return events created at or before this time (inclusive).

    Compared against the event's `processed_at` value.
    """

    limit: int
    """Maximum results per page. Default 1000, maximum 1000."""

    order: Literal["asc", "desc"]
    """Sort direction for results, ordered by the event's `processed_at`.

    Defaults to `asc` (chronological).
    """

    page: str
    """Opaque pagination cursor from a previous response's `next_page`."""

    types: List[BetaManagedAgentsBedrockSessionEventType]
    """Filter by event type.

    Values match the `type` field on returned events (for example, `user.message` or
    `agent.tool_use`). Omit to return all event types. If the service does not
    support MCP elicitation, a request that names `agent.mcp_elicitation` or
    `user.mcp_elicitation_response` fails with a 400 error. Send the request again
    without those types.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
    header.
    """
