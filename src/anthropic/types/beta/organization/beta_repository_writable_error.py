from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_repository_writable_error_details import BetaRepositoryWritableErrorDetails

__all__ = ["BetaRepositoryWritableError"]


class BetaRepositoryWritableError(BadRequestError):
    """
    An added entry of `read_only_repositories` names a repository that the Bundle grants write access to, and the request leaves `repositories` out.
    """

    error_code: Literal["repository_writable"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaRepositoryWritableErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
