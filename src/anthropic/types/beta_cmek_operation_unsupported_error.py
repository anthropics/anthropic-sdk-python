from typing_extensions import Literal

from .._exceptions import BadRequestError
from .beta_cmek_operation_unsupported_error_details import BetaCMEKOperationUnsupportedErrorDetails

__all__ = ["BetaCMEKOperationUnsupportedError"]


class BetaCMEKOperationUnsupportedError(BadRequestError):
    """
    The request is not supported for an organization that uses customer-managed encryption keys.
    """

    error_code: Literal["cmek_operation_unsupported"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaCMEKOperationUnsupportedErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
