from typing_extensions import Literal

from ..._models import BaseModel
from .beta_stop_details_resumption import BetaStopDetailsResumption

__all__ = ["BetaServerTimeoutStopDetails"]


class BetaServerTimeoutStopDetails(BaseModel):
    """The response reached the server timeout."""

    resumption: BetaStopDetailsResumption
    """Whether this stop has a token."""

    type: Literal["server_timeout"]
