from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["BetaTagKeyArchivedErrorDetails"]


class BetaTagKeyArchivedErrorDetails(BaseModel):
    """The tag key is archived.

    Values cannot be added to it, and a project's value for it can only be removed or sent back unchanged.
    """

    error_code: Literal["tag_key_archived"]
