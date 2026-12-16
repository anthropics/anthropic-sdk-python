from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["BetaUnknownTagKeyErrorDetails"]


class BetaUnknownTagKeyErrorDetails(BaseModel):
    """
    A key in `tags` does not exactly match the name of one of the organization's tag keys (case-sensitive).
    """

    error_code: Literal["unknown_tag_key"]
