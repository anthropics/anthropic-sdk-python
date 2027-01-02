from typing_extensions import Literal

from .._exceptions import ConflictError
from .beta_credential_host_in_use_error_details import BetaCredentialHostInUseErrorDetails

__all__ = ["BetaCredentialHostInUseError"]


class BetaCredentialHostInUseError(ConflictError):
    """
    `allowed_hosts` covers a host that a read-only credential of the Bundle also covers.
    """

    error_code: Literal["credential_host_in_use"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaCredentialHostInUseErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
