from typing_extensions import Literal

from ...._exceptions import ConflictError
from .beta_ip_allowlist_busy_error_details import BetaIPAllowlistBusyErrorDetails

__all__ = ["BetaIPAllowlistBusyError"]


class BetaIPAllowlistBusyError(ConflictError):
    """Other changes to the organization were in progress, so nothing was saved.

    Repeat the request.
    """

    error_code: Literal["ip_allowlist_busy"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaIPAllowlistBusyErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
