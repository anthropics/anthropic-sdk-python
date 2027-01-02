from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaIPAllowlistTooManyRangesErrorDetails"]


class BetaIPAllowlistTooManyRangesErrorDetails(BaseModel):
    """The list would grow past the most ranges it can hold."""

    error_code: Literal["ip_allowlist_too_many_ranges"]

    max_ranges: int
    """The most ranges the list can hold."""
