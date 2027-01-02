from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsSandboxPathSkill"]


class BetaManagedAgentsSandboxPathSkill(BaseModel):
    """
    A folder in the session's sandbox that contains skills, as returned in API responses.
    """

    path: str
    """Absolute path of the folder."""

    type: Literal["sandbox_path"]
