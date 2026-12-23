from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaModelContextWindowExceededStopDetails"]


class BetaModelContextWindowExceededStopDetails(BaseModel):
    """The turn filled the model's context window."""

    type: Literal["model_context_window_exceeded"]
