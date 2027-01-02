from typing_extensions import Literal

from .._exceptions import PermissionDeniedError
from .beta_ip_not_in_allowed_range_error_details import BetaIPNotInAllowedRangeErrorDetails

__all__ = ["BetaIPNotInAllowedRangeError"]


class BetaIPNotInAllowedRangeError(PermissionDeniedError):
    """
    The organization's IP allowlist is enforced, and the request came from an address outside it or from an unknown address.
    """

    error_code: Literal["ip_not_in_allowed_range"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaIPNotInAllowedRangeErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
