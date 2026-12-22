from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaIPAllowlistBusyErrorDetails"]


class BetaIPAllowlistBusyErrorDetails(BaseModel):
    """Other changes to the organization were in progress, so nothing was saved.

    Repeat the request.
    """

    error_code: Literal["ip_allowlist_busy"]
