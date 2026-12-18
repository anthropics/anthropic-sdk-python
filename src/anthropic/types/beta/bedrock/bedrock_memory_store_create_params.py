from __future__ import annotations

from typing import Dict, List, Optional
from typing_extensions import Required, TypedDict

from ...anthropic_beta_param import AnthropicBetaParam
from .beta_managed_agents_managed_memory_store_backend_param import BetaManagedAgentsManagedMemoryStoreBackendParam

__all__ = ["BedrockMemoryStoreCreateParams"]


class BedrockMemoryStoreCreateParams(TypedDict, total=False):
    name: Required[str]
    """
    The name of the memory store, 1 to 255 characters long, without control
    characters. Names don't have to be unique. Shown to the agent in sessions that
    attach the store.
    """

    backend: Optional[BetaManagedAgentsManagedMemoryStoreBackendParam]
    """Where the store's memories are kept.

    Omitted and null mean `{"type": "managed"}`. Can't be changed after create.
    """

    description: str
    """Free-text description of what the store contains, up to 1,024 characters.

    Shown to the agent in sessions that attach the store, so word it to be useful to
    the agent.
    """

    metadata: Dict[str, str]
    """Key-value pairs for your own use.

    At most 16 pairs, keys up to 64 characters, values up to 512 characters.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
    header.
    """
