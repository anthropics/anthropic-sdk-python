from typing import Union
from typing_extensions import Annotated, TypeAlias

from ...._models import UnionDiscriminator
from .beta_spend_limit_auto_raise_reverts_to_amount import BetaSpendLimitAutoRaiseRevertsToAmount
from .beta_spend_limit_auto_raise_reverts_to_inherited import BetaSpendLimitAutoRaiseRevertsToInherited

__all__ = ["BetaSpendLimitAutoRaiseRevertsTo"]

BetaSpendLimitAutoRaiseRevertsTo: TypeAlias = Annotated[
    Union[BetaSpendLimitAutoRaiseRevertsToAmount, BetaSpendLimitAutoRaiseRevertsToInherited], UnionDiscriminator("type")
]
"""
What the revert does: restore the member's earlier per-user amount, or remove this limit so an inherited one applies again.
"""
