from typing_extensions import Literal

from .._exceptions import BadRequestError
from .beta_credential_auth_required_error_details import BetaCredentialAuthRequiredErrorDetails

__all__ = ["BetaCredentialAuthRequiredError"]


class BetaCredentialAuthRequiredError(BadRequestError):
    """
    The update lets the credential match a request that it did not match before, or changes a setting in `auth`, and leaves the secret out.
    """

    error_code: Literal["credential_auth_required"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaCredentialAuthRequiredErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
