from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_repository_read_only_error_details import BetaRepositoryReadOnlyErrorDetails

__all__ = ["BetaRepositoryReadOnlyError"]


class BetaRepositoryReadOnlyError(BadRequestError):
    """
    An added entry of `repositories` would raise read-only access that the Bundle grants, and the request leaves `read_only_repositories` out.
    """

    error_code: Literal["repository_read_only"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaRepositoryReadOnlyErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
