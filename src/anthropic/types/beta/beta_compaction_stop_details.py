from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaCompactionStopDetails"]


class BetaCompactionStopDetails(BaseModel):
    """The server compacted the conversation."""

    type: Literal["compaction"]
