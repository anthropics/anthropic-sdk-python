from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaEligibilityListNotFoundErrorDetails"]


class BetaEligibilityListNotFoundErrorDetails(BaseModel):
    """No version of an eligibility list that the organization can read has this ID."""

    error_code: Literal["eligibility_list_not_found"]
