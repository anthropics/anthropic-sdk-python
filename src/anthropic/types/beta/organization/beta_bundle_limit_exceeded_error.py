from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_bundle_limit_exceeded_error_details import BetaBundleLimitExceededErrorDetails

__all__ = ["BetaBundleLimitExceededError"]


class BetaBundleLimitExceededError(BadRequestError):
    """The organization has reached the limit on Bundles."""

    error_code: Literal["bundle_limit_exceeded"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaBundleLimitExceededErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
