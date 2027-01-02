from typing_extensions import Literal

from ...._exceptions import NotFoundError
from .beta_eligibility_list_file_retired_error_details import BetaEligibilityListFileRetiredErrorDetails

__all__ = ["BetaEligibilityListFileRetiredError"]


class BetaEligibilityListFileRetiredError(NotFoundError):
    """The version's file has been retired.

    List the versions again and download the newest.
    """

    error_code: Literal["eligibility_list_file_retired"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaEligibilityListFileRetiredErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
