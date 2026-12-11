from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaIPAllowlistDuplicateRangeErrorDetails"]


class BetaIPAllowlistDuplicateRangeErrorDetails(BaseModel):
    """Two elements of `ip_ranges` are the same network."""

    error_code: Literal["ip_allowlist_duplicate_range"]

    ip_range: str
    """The network, normalized."""
