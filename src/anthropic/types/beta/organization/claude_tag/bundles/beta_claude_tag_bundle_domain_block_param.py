from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaClaudeTagBundleDomainBlockParam"]


class BetaClaudeTagBundleDomainBlockParam(TypedDict, total=False):
    """Refuse the requests."""

    type: Required[Literal["block"]]
