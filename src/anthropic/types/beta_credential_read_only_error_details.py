from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["BetaCredentialReadOnlyErrorDetails"]


class BetaCredentialReadOnlyErrorDetails(BaseModel):
    """The credential is read-only: it is changed in claude.ai."""

    error_code: Literal["credential_read_only"]
