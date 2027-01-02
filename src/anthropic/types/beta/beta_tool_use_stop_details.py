from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaToolUseStopDetails"]


class BetaToolUseStopDetails(BaseModel):
    """The model called one or more tools."""

    type: Literal["tool_use"]
