from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaManagedAgentsSessionAsyncToolsDisabled"]


class BetaManagedAgentsSessionAsyncToolsDisabled(BaseModel):
    """The agent waits for the results of its tool calls before resuming work."""

    type: Literal["disabled"]
