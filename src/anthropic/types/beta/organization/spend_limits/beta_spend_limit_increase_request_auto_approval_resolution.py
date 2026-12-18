from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["BetaSpendLimitIncreaseRequestAutoApprovalResolution"]


class BetaSpendLimitIncreaseRequestAutoApprovalResolution(BaseModel):
    """
    The request was approved automatically under the organization's
    auto-approval setting. The member's per-user limit for the request's
    `period` was raised by a fixed amount for the rest of that period. While
    the raise is in place, that limit's `auto_raise` field says when it
    expires.
    """

    amount: str
    """
    The per-user limit the approval set, as a non-negative integer decimal string in
    the minor unit of `currency`.
    """

    currency: str
    """ISO 4217 code of the currency of `amount` and `increase_amount`."""

    increase_amount: str
    """
    What the approval added to the limit that stopped the member, as a non-negative
    integer decimal string in the minor unit of `currency`.
    """

    type: Literal["auto_approval"]
    """Always `auto_approval` for this variant."""
