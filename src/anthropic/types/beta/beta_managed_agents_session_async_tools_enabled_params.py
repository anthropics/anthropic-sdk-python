from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaManagedAgentsSessionAsyncToolsEnabledParams"]


class BetaManagedAgentsSessionAsyncToolsEnabledParams(TypedDict, total=False):
    """The agent can keep working while its tool calls run."""

    type: Required[Literal["enabled"]]
