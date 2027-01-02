from typing_extensions import Literal

from .._exceptions import BadRequestError
from .beta_credential_host_not_allowed_error_details import BetaCredentialHostNotAllowedErrorDetails

__all__ = ["BetaCredentialHostNotAllowedError"]


class BetaCredentialHostNotAllowedError(BadRequestError):
    """The request includes a host that no credential may reach."""

    error_code: Literal["credential_host_not_allowed"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaCredentialHostNotAllowedErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
