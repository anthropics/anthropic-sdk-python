from typing_extensions import Literal

from ......_models import BaseModel

__all__ = ["BetaClaudeTagBundleDomainBlock"]


class BetaClaudeTagBundleDomainBlock(BaseModel):
    """Refuse the requests."""

    type: Literal["block"]
