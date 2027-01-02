from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["BetaCMEKNotRuledOutErrorDetails"]


class BetaCMEKNotRuledOutErrorDetails(BaseModel):
    """
    The request is not supported for an organization that may use customer-managed encryption keys.
    """

    error_code: Literal["cmek_not_ruled_out"]
