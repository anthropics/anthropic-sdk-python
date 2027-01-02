from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["BetaCredentialLimitExceededErrorDetails"]


class BetaCredentialLimitExceededErrorDetails(BaseModel):
    """The Bundle holds as many credentials as it can. Only a create returns this."""

    error_code: Literal["credential_limit_exceeded"]
