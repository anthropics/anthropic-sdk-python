from typing import Optional
from typing_extensions import Literal

from ..._models import BaseModel
from .beta_raw_content_block_delta import BetaRawContentBlockDelta

__all__ = ["BetaRawContentBlockDeltaEvent"]


class BetaRawContentBlockDeltaEvent(BaseModel):
    delta: BetaRawContentBlockDelta

    index: int

    type: Literal["content_block_delta"]

    replayed: Optional[bool] = None
    """`true` when the response that returned the token already showed this output."""
