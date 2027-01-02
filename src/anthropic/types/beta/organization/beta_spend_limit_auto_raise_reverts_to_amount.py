from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaSpendLimitAutoRaiseRevertsToAmount"]


class BetaSpendLimitAutoRaiseRevertsToAmount(BaseModel):
    """The member had a per-user limit before the raise.

    The revert restores
    this amount.
    """

    amount: str
    """
    The per-user limit the member had before the raise, as a non-negative integer
    decimal string in the minor unit of the limit's `currency`.
    """

    type: Literal["amount"]
    """Always `amount` for this variant."""
