from typing_extensions import Literal

from .._exceptions import BadRequestError
from .beta_credential_read_only_error_details import BetaCredentialReadOnlyErrorDetails

__all__ = ["BetaCredentialReadOnlyError"]


class BetaCredentialReadOnlyError(BadRequestError):
    """The credential is read-only: it is changed in claude.ai."""

    error_code: Literal["credential_read_only"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaCredentialReadOnlyErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
