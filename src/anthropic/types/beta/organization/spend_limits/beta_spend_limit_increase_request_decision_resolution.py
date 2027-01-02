from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["BetaSpendLimitIncreaseRequestDecisionResolution"]


class BetaSpendLimitIncreaseRequestDecisionResolution(BaseModel):
    """
    The request was resolved in some way other than automatic approval: an
    approve or deny call to this API, an admin's action in claude.ai, or an
    action by Anthropic.
    """

    type: Literal["decision"]
    """Always `decision` for this variant."""
