from typing_extensions import Literal

from ...._exceptions import NotFoundError
from .beta_eligibility_list_not_found_error_details import BetaEligibilityListNotFoundErrorDetails

__all__ = ["BetaEligibilityListNotFoundError"]


class BetaEligibilityListNotFoundError(NotFoundError):
    """No version of an eligibility list that the organization can read has this ID."""

    error_code: Literal["eligibility_list_not_found"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaEligibilityListNotFoundErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
