from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["BetaCredentialAlreadyExistsErrorDetails"]


class BetaCredentialAlreadyExistsErrorDetails(BaseModel):
    """
    Another credential of the Bundle has the same `allowed_hosts` and `path_prefixes`.
    """

    credential_id: str
    """That credential's identifier, starting with `apc_`."""

    error_code: Literal["credential_already_exists"]
