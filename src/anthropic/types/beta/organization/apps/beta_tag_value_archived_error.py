from typing_extensions import Literal

from ....._exceptions import BadRequestError
from .beta_tag_value_archived_error_details import BetaTagValueArchivedErrorDetails

__all__ = ["BetaTagValueArchivedError"]


class BetaTagValueArchivedError(BadRequestError):
    """
    The tag key accepts any value except the archived values on its list, and this is one of them, so only a project that already has it can keep it. Use another value.
    """

    error_code: Literal["tag_value_archived"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaTagValueArchivedErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
