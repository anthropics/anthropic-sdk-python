from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["DeletedTelemetryDestination"]


class DeletedTelemetryDestination(BaseModel):
    """Confirmation that a destination was deleted."""

    telemetry_destination_id: str
    """ID of the deleted destination (`tdst_...`)."""

    type: Literal["telemetry_destination_deleted"]
