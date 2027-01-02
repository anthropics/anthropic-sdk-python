from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaIPAllowlistCannotRemoveLastRangeErrorDetails"]


class BetaIPAllowlistCannotRemoveLastRangeErrorDetails(BaseModel):
    """The list cannot be empty while it is enforced.

    Add a range, or turn enforcement off first.
    """

    error_code: Literal["ip_allowlist_cannot_remove_last_range"]
