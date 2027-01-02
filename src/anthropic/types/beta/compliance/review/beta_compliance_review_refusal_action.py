from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["BetaComplianceReviewRefusalAction"]


class BetaComplianceReviewRefusalAction(BaseModel):
    """At least one listed message ended in a refusal."""

    type: Literal["refusal"]
