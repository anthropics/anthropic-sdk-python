from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaManagedAgentsSessionAsyncToolsDisabledParams"]


class BetaManagedAgentsSessionAsyncToolsDisabledParams(TypedDict, total=False):
    """The agent waits for the results of its tool calls before resuming work."""

    type: Required[Literal["disabled"]]
