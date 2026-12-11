from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_ip_allowlist_range_too_broad_error_details import BetaIPAllowlistRangeTooBroadErrorDetails

__all__ = ["BetaIPAllowlistRangeTooBroadError"]


class BetaIPAllowlistRangeTooBroadError(BadRequestError):
    """A range the request adds is broader than the API accepts."""

    error_code: Literal["ip_allowlist_range_too_broad"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaIPAllowlistRangeTooBroadErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
