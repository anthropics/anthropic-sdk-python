from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["BetaTagKeyNotListErrorDetails"]


class BetaTagKeyNotListErrorDetails(BaseModel):
    """
    The tag key accepts any value, so this API does not list its values or add values to it. An owner can switch it to a list in claude.ai's settings.
    """

    error_code: Literal["tag_key_not_list"]
