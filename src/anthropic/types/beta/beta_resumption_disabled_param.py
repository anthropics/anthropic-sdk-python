from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaResumptionDisabledParam"]


class BetaResumptionDisabledParam(TypedDict, total=False):
    """End the response at a limit."""

    type: Required[Literal["disabled"]]
