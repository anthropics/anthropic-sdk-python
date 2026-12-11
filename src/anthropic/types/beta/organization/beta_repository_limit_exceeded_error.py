from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_repository_limit_exceeded_error_details import BetaRepositoryLimitExceededErrorDetails

__all__ = ["BetaRepositoryLimitExceededError"]


class BetaRepositoryLimitExceededError(BadRequestError):
    """
    The update adds an entry, and the request or the Bundle would hold more than the limit.
    """

    error_code: Literal["repository_limit_exceeded"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaRepositoryLimitExceededErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
