from __future__ import annotations

from typing import Optional
from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaResumptionEnabledParam"]


class BetaResumptionEnabledParam(TypedDict, total=False):
    """Pause the turn at a limit."""

    type: Required[Literal["enabled"]]

    token: Optional[str]
    """
    The token in `stop_details.resumption` of the response that this request
    continues.
    """
