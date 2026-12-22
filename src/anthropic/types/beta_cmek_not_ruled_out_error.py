from typing_extensions import Literal

from .._exceptions import BadRequestError
from .beta_cmek_not_ruled_out_error_details import BetaCMEKNotRuledOutErrorDetails

__all__ = ["BetaCMEKNotRuledOutError"]


class BetaCMEKNotRuledOutError(BadRequestError):
    """
    The request is not supported for an organization that may use customer-managed encryption keys.
    """

    error_code: Literal["cmek_not_ruled_out"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaCMEKNotRuledOutErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
