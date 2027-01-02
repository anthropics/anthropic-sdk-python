from typing import List, Optional
from typing_extensions import Literal

from ..._models import BaseModel
from .beta_text_citation import BetaTextCitation

__all__ = ["BetaIncompleteTextBlock"]


class BetaIncompleteTextBlock(BaseModel):
    citations: Optional[List[BetaTextCitation]] = None

    text: str

    type: Literal["incomplete_text"]
