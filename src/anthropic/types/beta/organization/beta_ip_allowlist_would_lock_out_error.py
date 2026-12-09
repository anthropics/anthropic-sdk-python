from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_ip_allowlist_would_lock_out_error_details import BetaIPAllowlistWouldLockOutErrorDetails

__all__ = ["BetaIPAllowlistWouldLockOutError"]


class BetaIPAllowlistWouldLockOutError(BadRequestError):
    """
    The list is enforced, and the new list leaves out the address the request came from.
    """

    error_code: Literal["ip_allowlist_would_lock_out"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaIPAllowlistWouldLockOutErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
