from __future__ import annotations

from typing import Dict, List, Optional
from typing_extensions import Required, TypedDict

from .....anthropic_beta_param import AnthropicBetaParam

__all__ = ["TagUpdateParams"]


class TagUpdateParams(TypedDict, total=False):
    tags: Required[Dict[str, Optional[str]]]
    """Changes to merge into the project's tags, at most 64 tag keys.

    Each name must match a tag key's `key` exactly, including letter case. A string
    of 1 to 256 characters sets or replaces the tag key's value, and `null` removes
    it. Tag keys that you don't name keep their values, and `{}` changes nothing.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `ce-project-tags-2026-10-09` in
    this header.
    """
