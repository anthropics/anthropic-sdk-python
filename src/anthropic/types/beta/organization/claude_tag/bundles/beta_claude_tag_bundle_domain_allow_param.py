from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaClaudeTagBundleDomainAllowParam"]


class BetaClaudeTagBundleDomainAllowParam(TypedDict, total=False):
    """Let the requests through."""

    type: Required[Literal["allow"]]
