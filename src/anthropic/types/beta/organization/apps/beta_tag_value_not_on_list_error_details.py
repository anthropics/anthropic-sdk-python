from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["BetaTagValueNotOnListErrorDetails"]


class BetaTagValueNotOnListErrorDetails(BaseModel):
    """
    The tag key accepts only its active listed values, or the value the project already has. Add the value to the list first; an archived value must be made active again in claude.ai's settings.
    """

    error_code: Literal["tag_value_not_on_list"]
