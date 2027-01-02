from typing_extensions import Literal

from ....._exceptions import BadRequestError
from .beta_too_many_unlisted_tag_values_error_details import BetaTooManyUnlistedTagValuesErrorDetails

__all__ = ["BetaTooManyUnlistedTagValuesError"]


class BetaTooManyUnlistedTagValuesError(BadRequestError):
    """
    The tag key accepts any value and has reached its limit of different values that are not on its list. Use a value it has had before, use another tag key, or have an owner switch it to a list in claude.ai's settings and add the value to the list.
    """

    error_code: Literal["too_many_unlisted_tag_values"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaTooManyUnlistedTagValuesErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
