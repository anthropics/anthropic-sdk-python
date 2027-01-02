from typing_extensions import Literal

from .._exceptions import BadRequestError
from .beta_credential_limit_exceeded_error_details import BetaCredentialLimitExceededErrorDetails

__all__ = ["BetaCredentialLimitExceededError"]


class BetaCredentialLimitExceededError(BadRequestError):
    """The Bundle holds as many credentials as it can. Only a create returns this."""

    error_code: Literal["credential_limit_exceeded"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaCredentialLimitExceededErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
