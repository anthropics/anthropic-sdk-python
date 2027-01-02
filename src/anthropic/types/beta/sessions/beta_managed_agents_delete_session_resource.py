from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsDeleteSessionResource"]


class BetaManagedAgentsDeleteSessionResource(BaseModel):
    """Confirmation of resource deletion."""

    id: str
    """Deprecated: Use `session_resource_id` instead; `id` always has the same value."""

    session_resource_id: str
    """ID of the deleted session resource."""

    type: Literal["session_resource_deleted"]
