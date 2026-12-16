from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["BetaTooManyUnlistedTagValuesErrorDetails"]


class BetaTooManyUnlistedTagValuesErrorDetails(BaseModel):
    """
    The tag key accepts any value and has reached its limit of different values that are not on its list. Use a value it has had before, use another tag key, or have an owner switch it to a list in claude.ai's settings and add the value to the list.
    """

    error_code: Literal["too_many_unlisted_tag_values"]
