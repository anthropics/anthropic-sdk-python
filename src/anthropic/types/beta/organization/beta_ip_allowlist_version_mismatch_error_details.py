from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaIPAllowlistVersionMismatchErrorDetails"]


class BetaIPAllowlistVersionMismatchErrorDetails(BaseModel):
    """The list has changed since `ip_ranges_version` was read, so nothing was saved.

    Read the list again.
    """

    error_code: Literal["ip_allowlist_version_mismatch"]
