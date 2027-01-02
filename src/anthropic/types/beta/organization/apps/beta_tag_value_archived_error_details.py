from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["BetaTagValueArchivedErrorDetails"]


class BetaTagValueArchivedErrorDetails(BaseModel):
    """
    The tag key accepts any value except the archived values on its list, and this is one of them, so only a project that already has it can keep it. Use another value.
    """

    error_code: Literal["tag_value_archived"]
