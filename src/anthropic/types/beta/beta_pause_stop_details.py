from typing_extensions import Literal

from ..._models import BaseModel
from .beta_stop_details_resumption import BetaStopDetailsResumption

__all__ = ["BetaPauseStopDetails"]


class BetaPauseStopDetails(BaseModel):
    """The server paused the turn.

    The caller continues it by sending the request again with the response's content at the end of `messages` in an `assistant` message. That request also sends the token, or disables `resumption`.
    """

    resumption: BetaStopDetailsResumption
    """Whether this stop has a token."""

    type: Literal["pause_turn"]
