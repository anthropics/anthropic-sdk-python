from typing import Optional
from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaRawContentBlockStopEvent"]


class BetaRawContentBlockStopEvent(BaseModel):
    index: int

    type: Literal["content_block_stop"]

    incomplete: Optional[bool] = None
    """
    `true` when the block is left out of `content`, because the response stopped or
    a fallback model took over before the block was complete. A `fallback` block
    that follows has the same `index`. Do not run an incomplete `tool_use` block, or
    parse the input of an incomplete `tool_use`, `server_tool_use` or `mcp_tool_use`
    block. `false` when the block is in `content`.
    """
