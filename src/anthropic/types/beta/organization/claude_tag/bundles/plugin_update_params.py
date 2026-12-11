from __future__ import annotations

from typing import List, Optional
from typing_extensions import TypedDict

from ......_types import SequenceNotStr
from .....anthropic_beta_param import AnthropicBetaParam

__all__ = ["PluginUpdateParams"]


class PluginUpdateParams(TypedDict, total=False):
    plugin_ids: Optional[SequenceNotStr[str]]
    """The Plugins the Bundle is to hold, which replace the whole list.

    Each one the update adds is an identifier starting with `plugin_`, and entries
    the Bundle already holds can be sent back as they are. At most 200 distinct
    entries when the update adds one. Null or an empty list clears it.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send
    `experimental-claude-tag-2026-10-21` in this header.
    """
