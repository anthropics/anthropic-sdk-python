from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["BetaCredentialAuthRequiredErrorDetails"]


class BetaCredentialAuthRequiredErrorDetails(BaseModel):
    """
    The update lets the credential match a request that it did not match before, or changes a setting in `auth`, and leaves the secret out.
    """

    error_code: Literal["credential_auth_required"]
