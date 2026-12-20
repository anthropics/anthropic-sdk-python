from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaManagedAgentsBedrockMCPElicitationCancelParam"]


class BetaManagedAgentsBedrockMCPElicitationCancelParam(TypedDict, total=False):
    """The person left without choosing. The tool call ends with an error result."""

    type: Required[Literal["cancel"]]
