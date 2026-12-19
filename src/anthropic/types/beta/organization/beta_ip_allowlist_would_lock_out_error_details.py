from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaIPAllowlistWouldLockOutErrorDetails"]


class BetaIPAllowlistWouldLockOutErrorDetails(BaseModel):
    """
    The list is enforced, and the new list leaves out the address the request came from.
    """

    current_ip: str
    """The address the request came from."""

    error_code: Literal["ip_allowlist_would_lock_out"]
