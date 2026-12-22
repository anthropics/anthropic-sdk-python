from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaManagedAgentsSessionAsyncToolsEnabled"]


class BetaManagedAgentsSessionAsyncToolsEnabled(BaseModel):
    """The agent can keep working while its tool calls run."""

    type: Literal["enabled"]
