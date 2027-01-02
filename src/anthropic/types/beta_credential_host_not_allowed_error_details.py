from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["BetaCredentialHostNotAllowedErrorDetails"]


class BetaCredentialHostNotAllowedErrorDetails(BaseModel):
    """The request includes a host that no credential may reach."""

    error_code: Literal["credential_host_not_allowed"]
