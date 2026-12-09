from typing_extensions import Literal

from ...._exceptions import ConflictError
from .beta_ip_allowlist_version_mismatch_error_details import BetaIPAllowlistVersionMismatchErrorDetails

__all__ = ["BetaIPAllowlistVersionMismatchError"]


class BetaIPAllowlistVersionMismatchError(ConflictError):
    """The list has changed since `ip_ranges_version` was read, so nothing was saved.

    Read the list again.
    """

    error_code: Literal["ip_allowlist_version_mismatch"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaIPAllowlistVersionMismatchErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
