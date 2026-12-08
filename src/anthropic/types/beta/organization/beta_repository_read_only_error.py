from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_repository_read_only_error_details import BetaRepositoryReadOnlyErrorDetails

__all__ = ["BetaRepositoryReadOnlyError"]


class BetaRepositoryReadOnlyError(BadRequestError):
    """An added entry would raise read-only access that the Bundle grants.

    Read-only access is changed in claude.ai.
    """

    error_code: Literal["repository_read_only"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaRepositoryReadOnlyErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
