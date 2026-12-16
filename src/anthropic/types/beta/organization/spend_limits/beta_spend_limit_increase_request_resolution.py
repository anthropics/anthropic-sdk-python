from typing import Union
from typing_extensions import Annotated, TypeAlias

from ....._models import UnionDiscriminator
from .beta_spend_limit_increase_request_decision_resolution import BetaSpendLimitIncreaseRequestDecisionResolution
from .beta_spend_limit_increase_request_auto_approval_resolution import (
    BetaSpendLimitIncreaseRequestAutoApprovalResolution,
)

__all__ = ["BetaSpendLimitIncreaseRequestResolution"]

BetaSpendLimitIncreaseRequestResolution: TypeAlias = Annotated[
    Union[BetaSpendLimitIncreaseRequestDecisionResolution, BetaSpendLimitIncreaseRequestAutoApprovalResolution],
    UnionDiscriminator("type"),
]
"""
How the request was resolved: `auto_approval` when it was approved automatically under the organization's auto-approval setting, and `decision` for every other resolution (an approve or deny call to this API, an admin's action in claude.ai, or an action by Anthropic).
"""
