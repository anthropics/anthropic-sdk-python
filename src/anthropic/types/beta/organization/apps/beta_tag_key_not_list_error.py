from typing_extensions import Literal

from ....._exceptions import BadRequestError
from .beta_tag_key_not_list_error_details import BetaTagKeyNotListErrorDetails

__all__ = ["BetaTagKeyNotListError"]


class BetaTagKeyNotListError(BadRequestError):
    """
    The tag key accepts any value, so this API does not list its values or add values to it. An owner can switch it to a list in claude.ai's settings.
    """

    error_code: Literal["tag_key_not_list"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaTagKeyNotListErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
