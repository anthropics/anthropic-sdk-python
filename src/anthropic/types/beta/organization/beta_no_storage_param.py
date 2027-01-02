from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaNoStorageParam"]


class BetaNoStorageParam(TypedDict, total=False):
    """The organization's zero data retention applies. For `safeguards_storage` only."""

    type: Required[Literal["none"]]
