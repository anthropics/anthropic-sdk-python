from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["BetaCredentialHostInUseErrorDetails"]


class BetaCredentialHostInUseErrorDetails(BaseModel):
    """
    `allowed_hosts` covers a host that a read-only credential of the Bundle also covers.
    """

    credential_id: str
    """That credential's identifier, starting with `apc_`."""

    error_code: Literal["credential_host_in_use"]
