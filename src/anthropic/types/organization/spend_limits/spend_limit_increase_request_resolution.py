from typing import Union
from typing_extensions import Annotated, TypeAlias

from ...._models import UnionDiscriminator
from .spend_limit_increase_request_decision_resolution import SpendLimitIncreaseRequestDecisionResolution
from .spend_limit_increase_request_auto_approval_resolution import SpendLimitIncreaseRequestAutoApprovalResolution

__all__ = ["SpendLimitIncreaseRequestResolution"]

SpendLimitIncreaseRequestResolution: TypeAlias = Annotated[
    Union[SpendLimitIncreaseRequestDecisionResolution, SpendLimitIncreaseRequestAutoApprovalResolution],
    UnionDiscriminator("type"),
]
"""
How the request was resolved: `auto_approval` when it was approved automatically under the organization's auto-approval setting, and `decision` for every other resolution (an approve or deny call to this API, an admin's action in claude.ai, or an action by Anthropic).
"""
