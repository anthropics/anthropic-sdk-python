from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["BetaManagedAgentsBedrockMCPElicitationCancel"]


class BetaManagedAgentsBedrockMCPElicitationCancel(BaseModel):
    """The person left without choosing. The tool call ends with an error result."""

    type: Literal["cancel"]
