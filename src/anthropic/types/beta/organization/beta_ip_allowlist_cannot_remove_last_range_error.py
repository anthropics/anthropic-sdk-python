from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_ip_allowlist_cannot_remove_last_range_error_details import BetaIPAllowlistCannotRemoveLastRangeErrorDetails

__all__ = ["BetaIPAllowlistCannotRemoveLastRangeError"]


class BetaIPAllowlistCannotRemoveLastRangeError(BadRequestError):
    """The list cannot be empty while it is enforced.

    Add a range, or turn enforcement off first.
    """

    error_code: Literal["ip_allowlist_cannot_remove_last_range"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaIPAllowlistCannotRemoveLastRangeErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
