from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["SpendLimitAutoRaiseRevertsToInherited"]


class SpendLimitAutoRaiseRevertsToInherited(BaseModel):
    """The member had no per-user limit for this period before the raise.

    The
    revert removes this limit, and any inherited limit applies again.
    """

    type: Literal["inherited"]
    """Always `inherited` for this variant."""
