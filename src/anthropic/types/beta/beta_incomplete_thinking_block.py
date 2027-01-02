from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaIncompleteThinkingBlock"]


class BetaIncompleteThinkingBlock(BaseModel):
    thinking: str

    type: Literal["incomplete_thinking"]
