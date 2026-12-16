from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["BetaCMEKOperationUnsupportedErrorDetails"]


class BetaCMEKOperationUnsupportedErrorDetails(BaseModel):
    """
    The request is not supported for an organization that uses customer-managed encryption keys.
    """

    error_code: Literal["cmek_operation_unsupported"]
