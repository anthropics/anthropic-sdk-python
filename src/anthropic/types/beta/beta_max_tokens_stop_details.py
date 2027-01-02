from typing_extensions import Literal

from ..._models import BaseModel
from .beta_stop_details_resumption import BetaStopDetailsResumption

__all__ = ["BetaMaxTokensStopDetails"]


class BetaMaxTokensStopDetails(BaseModel):
    """The response reached `max_tokens`."""

    resumption: BetaStopDetailsResumption
    """Whether this stop has a token."""

    type: Literal["max_tokens"]
