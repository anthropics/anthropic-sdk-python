from typing_extensions import Literal

from ......_models import BaseModel

__all__ = ["BetaClaudeTagBundleDomainAllow"]


class BetaClaudeTagBundleDomainAllow(BaseModel):
    """Let the requests through."""

    type: Literal["allow"]
