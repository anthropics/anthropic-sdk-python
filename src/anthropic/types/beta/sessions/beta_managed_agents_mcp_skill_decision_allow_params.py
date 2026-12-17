from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaManagedAgentsMCPSkillDecisionAllowParams"]


class BetaManagedAgentsMCPSkillDecisionAllowParams(TypedDict, total=False):
    """Allows the read."""

    type: Required[Literal["allow"]]
