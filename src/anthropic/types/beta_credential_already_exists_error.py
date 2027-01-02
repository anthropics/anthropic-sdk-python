from typing_extensions import Literal

from .._exceptions import ConflictError
from .beta_credential_already_exists_error_details import BetaCredentialAlreadyExistsErrorDetails

__all__ = ["BetaCredentialAlreadyExistsError"]


class BetaCredentialAlreadyExistsError(ConflictError):
    """
    Another credential of the Bundle has the same `allowed_hosts` and `path_prefixes`.
    """

    error_code: Literal["credential_already_exists"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaCredentialAlreadyExistsErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
