from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaStopSequenceStopDetails"]


class BetaStopSequenceStopDetails(BaseModel):
    """The model wrote a stop sequence."""

    type: Literal["stop_sequence"]
