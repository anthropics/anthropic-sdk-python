from datetime import datetime

from ..._models import BaseModel
from .spend_limit_auto_raise_reverts_to import SpendLimitAutoRaiseRevertsTo

__all__ = ["SpendLimitAutoRaise"]


class SpendLimitAutoRaise(BaseModel):
    """
    An automatic raise on a per-user limit, set when a member's spend-limit
    increase request was approved automatically. Anthropic reverts the limit
    some time after `expires_at`, unless it is set to a different amount
    first.
    """

    expires_at: datetime
    """
    RFC 3339 datetime at which the raise expires: the start of the limit's next
    period. The limit keeps the raised amount until Anthropic reverts it some time
    later, so this can be in the past.
    """

    reverts_to: SpendLimitAutoRaiseRevertsTo
    """
    What the revert does: restore the member's earlier per-user amount, or remove
    this limit so an inherited one applies again.
    """

    spend_limit_increase_request_id: str
    """
    Tagged ID (`slir_...`) of the spend-limit increase request whose automatic
    approval set this limit.
    """
