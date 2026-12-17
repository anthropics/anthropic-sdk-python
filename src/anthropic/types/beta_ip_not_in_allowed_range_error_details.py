from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["BetaIPNotInAllowedRangeErrorDetails"]


class BetaIPNotInAllowedRangeErrorDetails(BaseModel):
    """
    The organization's IP allowlist is enforced, and the request came from an address outside it or from an unknown address.
    """

    error_code: Literal["ip_not_in_allowed_range"]
