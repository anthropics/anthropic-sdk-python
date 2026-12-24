from typing_extensions import Literal

from ....._exceptions import BadRequestError
from .beta_tag_key_archived_error_details import BetaTagKeyArchivedErrorDetails

__all__ = ["BetaTagKeyArchivedError"]


class BetaTagKeyArchivedError(BadRequestError):
    """The tag key is archived.

    Values cannot be added to it, and a project's value for it can only be removed or sent back unchanged.
    """

    error_code: Literal["tag_key_archived"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaTagKeyArchivedErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
