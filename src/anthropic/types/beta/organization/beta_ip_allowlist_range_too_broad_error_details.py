from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaIPAllowlistRangeTooBroadErrorDetails"]


class BetaIPAllowlistRangeTooBroadErrorDetails(BaseModel):
    """A range the request adds is broader than the API accepts."""

    error_code: Literal["ip_allowlist_range_too_broad"]

    ip_range: str
    """The range, normalized."""

    min_prefix_length: int
    """The shortest prefix accepted for the range's IP version."""
