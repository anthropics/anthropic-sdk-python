from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaManagedAgentsAskOncePolicy"]


class BetaManagedAgentsAskOncePolicy(BaseModel):
    """The agent asks for confirmation once for each version of a skill in a session."""

    type: Literal["ask_once"]
