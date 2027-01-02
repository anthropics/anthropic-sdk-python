from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["BetaManagedAgentsBedrockMCPElicitationDecline"]


class BetaManagedAgentsBedrockMCPElicitationDecline(BaseModel):
    """The person said no. The tool call ends with an error result."""

    type: Literal["decline"]
