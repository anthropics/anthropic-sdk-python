from typing_extensions import Literal

from ....._exceptions import BadRequestError
from .beta_tag_value_not_on_list_error_details import BetaTagValueNotOnListErrorDetails

__all__ = ["BetaTagValueNotOnListError"]


class BetaTagValueNotOnListError(BadRequestError):
    """
    The tag key accepts only its active listed values, or the value the project already has. Add the value to the list first; an archived value must be made active again in claude.ai's settings.
    """

    error_code: Literal["tag_value_not_on_list"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaTagValueNotOnListErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
