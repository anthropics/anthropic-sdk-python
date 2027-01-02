from typing_extensions import Literal

from ....._exceptions import BadRequestError
from .beta_too_many_listed_tag_values_error_details import BetaTooManyListedTagValuesErrorDetails

__all__ = ["BetaTooManyListedTagValuesError"]


class BetaTooManyListedTagValuesError(BadRequestError):
    """The tag key already has the maximum number of active values on its list.

    Archive values in claude.ai's settings first.
    """

    error_code: Literal["too_many_listed_tag_values"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaTooManyListedTagValuesErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
