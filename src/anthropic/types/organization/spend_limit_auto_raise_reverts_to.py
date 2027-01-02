from typing import Union
from typing_extensions import Annotated, TypeAlias

from ..._models import UnionDiscriminator
from .spend_limit_auto_raise_reverts_to_amount import SpendLimitAutoRaiseRevertsToAmount
from .spend_limit_auto_raise_reverts_to_inherited import SpendLimitAutoRaiseRevertsToInherited

__all__ = ["SpendLimitAutoRaiseRevertsTo"]

SpendLimitAutoRaiseRevertsTo: TypeAlias = Annotated[
    Union[SpendLimitAutoRaiseRevertsToAmount, SpendLimitAutoRaiseRevertsToInherited], UnionDiscriminator("type")
]
"""
What the revert does: restore the member's earlier per-user amount, or remove this limit so an inherited one applies again.
"""
