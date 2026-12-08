from __future__ import annotations

from typing import List
from typing_extensions import Required, TypedDict

from ....anthropic_beta_param import AnthropicBetaParam

__all__ = ["BedrockMemoryDeleteParams"]


class BedrockMemoryDeleteParams(TypedDict, total=False):
    memory_store_id: Required[str]
    """The ID of the memory store that holds the memory (`memstore_...`)."""

    expected_content_sha256: str
    """
    Delete the memory only if its current `content_sha256` equals this value, given
    as 64 lowercase hexadecimal characters. Omit it to delete unconditionally. If
    the hashes differ, the request fails with HTTP status 409 and nothing is
    deleted.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
    header.
    """
