from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaBundleLimitExceededErrorDetails"]


class BetaBundleLimitExceededErrorDetails(BaseModel):
    """The organization has reached the limit on Bundles."""

    error_code: Literal["bundle_limit_exceeded"]
