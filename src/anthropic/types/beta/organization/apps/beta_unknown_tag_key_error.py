from typing_extensions import Literal

from ....._exceptions import BadRequestError
from .beta_unknown_tag_key_error_details import BetaUnknownTagKeyErrorDetails

__all__ = ["BetaUnknownTagKeyError"]


class BetaUnknownTagKeyError(BadRequestError):
    """
    A key in `tags` does not exactly match the name of one of the organization's tag keys (case-sensitive).
    """

    error_code: Literal["unknown_tag_key"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaUnknownTagKeyErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
