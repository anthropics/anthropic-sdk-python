from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaInvalidTagValueErrorDetails"]


class BetaInvalidTagValueErrorDetails(BaseModel):
    """
    A tag value is not a string of 1 to 256 characters with no leading or trailing whitespace, no `anthropic:` prefix in any letter case, and no control, line-break, invisible or blank-looking characters. A project's tags also take `null`, which removes a key's value.
    """

    error_code: Literal["invalid_tag_value"]
