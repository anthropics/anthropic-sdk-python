from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaManagedAgentsMCPSkillsDisabledParams"]


class BetaManagedAgentsMCPSkillsDisabledParams(TypedDict, total=False):
    """The agent cannot read this server's skills."""

    type: Required[Literal["disabled"]]
