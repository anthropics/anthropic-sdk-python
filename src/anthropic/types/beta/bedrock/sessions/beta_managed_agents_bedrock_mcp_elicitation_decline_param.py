from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaManagedAgentsBedrockMCPElicitationDeclineParam"]


class BetaManagedAgentsBedrockMCPElicitationDeclineParam(TypedDict, total=False):
    """The person said no. The tool call ends with an error result."""

    type: Required[Literal["decline"]]
