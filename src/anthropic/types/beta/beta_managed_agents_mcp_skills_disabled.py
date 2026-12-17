from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaManagedAgentsMCPSkillsDisabled"]


class BetaManagedAgentsMCPSkillsDisabled(BaseModel):
    """The agent cannot read this server's skills."""

    type: Literal["disabled"]
