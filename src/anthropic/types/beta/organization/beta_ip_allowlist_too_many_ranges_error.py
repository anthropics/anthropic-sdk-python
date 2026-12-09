from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_ip_allowlist_too_many_ranges_error_details import BetaIPAllowlistTooManyRangesErrorDetails

__all__ = ["BetaIPAllowlistTooManyRangesError"]


class BetaIPAllowlistTooManyRangesError(BadRequestError):
    """The list would grow past the most ranges it can hold."""

    error_code: Literal["ip_allowlist_too_many_ranges"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaIPAllowlistTooManyRangesErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
