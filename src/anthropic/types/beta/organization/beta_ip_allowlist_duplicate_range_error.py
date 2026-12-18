from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_ip_allowlist_duplicate_range_error_details import BetaIPAllowlistDuplicateRangeErrorDetails

__all__ = ["BetaIPAllowlistDuplicateRangeError"]


class BetaIPAllowlistDuplicateRangeError(BadRequestError):
    """Two elements of `ip_ranges` are the same network."""

    error_code: Literal["ip_allowlist_duplicate_range"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaIPAllowlistDuplicateRangeErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
