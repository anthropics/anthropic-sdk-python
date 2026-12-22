from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["BetaCredentialHostRestrictedErrorDetails"]


class BetaCredentialHostRestrictedErrorDetails(BaseModel):
    """
    The organization has a network rule that blocks requests to a host in the request or requires approval for them.
    """

    error_code: Literal["credential_host_restricted"]
