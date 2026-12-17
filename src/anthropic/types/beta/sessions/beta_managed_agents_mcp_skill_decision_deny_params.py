from __future__ import annotations

from typing import Optional
from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaManagedAgentsMCPSkillDecisionDenyParams"]


class BetaManagedAgentsMCPSkillDecisionDenyParams(TypedDict, total=False):
    """Denies the read. The agent receives an error result instead."""

    type: Required[Literal["deny"]]

    message: Optional[str]
    """Optional text that tells the agent why the read was denied.

    Maximum 10,000 characters.
    """
