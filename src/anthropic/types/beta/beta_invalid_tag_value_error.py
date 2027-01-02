from typing_extensions import Literal

from ..._exceptions import BadRequestError
from .beta_invalid_tag_value_error_details import BetaInvalidTagValueErrorDetails

__all__ = ["BetaInvalidTagValueError"]


class BetaInvalidTagValueError(BadRequestError):
    """
    A tag value is not a string of 1 to 256 characters with no leading or trailing whitespace, no `anthropic:` prefix in any letter case, and no control, line-break, invisible or blank-looking characters. A project's tags also take `null`, which removes a key's value.
    """

    error_code: Literal["invalid_tag_value"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaInvalidTagValueErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
