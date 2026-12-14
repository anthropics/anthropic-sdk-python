from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_repository_not_available_error_details import BetaRepositoryNotAvailableErrorDetails

__all__ = ["BetaRepositoryNotAvailableError"]


class BetaRepositoryNotAvailableError(BadRequestError):
    """An added entry names nothing available to the organization."""

    error_code: Literal["repository_not_available"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaRepositoryNotAvailableErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
