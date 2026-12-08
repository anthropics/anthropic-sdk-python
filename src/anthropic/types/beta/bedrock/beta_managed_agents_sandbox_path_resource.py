from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsSandboxPathResource"]


class BetaManagedAgentsSandboxPathResource(BaseModel):
    """A folder or file that the session's sandbox already holds."""

    id: str
    """Unique identifier of the resource."""

    created_at: datetime
    """When the resource was created."""

    description: Optional[str] = None
    """What the path holds. Null if unset."""

    instructions: Optional[str] = None
    """How the agent should use the path. Null if unset."""

    is_output: bool
    """Whether the agent writes finished work here."""

    path: str
    """Absolute path of the folder or file."""

    type: Literal["sandbox_path"]

    updated_at: datetime
    """When the resource was last updated."""
