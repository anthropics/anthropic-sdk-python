from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaEndTurnStopDetails"]


class BetaEndTurnStopDetails(BaseModel):
    """The model reached a natural stopping point."""

    type: Literal["end_turn"]
