from __future__ import annotations

from typing import List
from typing_extensions import Required, TypedDict

from .....anthropic_beta_param import AnthropicBetaParam
from ...beta_managed_agents_bedrock_delta_type import BetaManagedAgentsBedrockDeltaType

__all__ = ["BedrockEventStreamParams"]


class BedrockEventStreamParams(TypedDict, total=False):
    session_id: Required[str]
    """Unique identifier of the session the thread belongs to."""

    event_deltas: List[BetaManagedAgentsBedrockDeltaType]
    """
    When set, this connection also receives streaming deltas (`event_start`,
    `event_delta`) while an event is being produced, before the event itself
    arrives. Deltas are best-effort; when the final event is produced it carries the
    complete content. A model request that ends early (an error or interrupt)
    produces no final event — its terminal `span.model_request_end` closes the
    preview. Accepts one or more event types to preview and may be repeated:
    `agent.message` streams `content_delta` fragments; `agent.thinking` is
    start-only — a signal that the agent has begun extended thinking, concluded by
    the `agent.thinking` event itself. Only previews of the requested event types
    are sent.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
    header.
    """
