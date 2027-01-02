from typing_extensions import Literal

from .._exceptions import BadRequestError
from .beta_credential_host_restricted_error_details import BetaCredentialHostRestrictedErrorDetails

__all__ = ["BetaCredentialHostRestrictedError"]


class BetaCredentialHostRestrictedError(BadRequestError):
    """
    The organization has a network rule that blocks requests to a host in the request or requires approval for them.
    """

    error_code: Literal["credential_host_restricted"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaCredentialHostRestrictedErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
