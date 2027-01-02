from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_repository_renamed_error_details import BetaRepositoryRenamedErrorDetails

__all__ = ["BetaRepositoryRenamedError"]


class BetaRepositoryRenamedError(BadRequestError):
    """
    An added entry is a former name of a repository that is available to the organization.
    """

    error_code: Literal["repository_renamed"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaRepositoryRenamedErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
