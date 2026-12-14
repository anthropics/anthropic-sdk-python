from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaDeletedTelemetryDestination"]


class BetaDeletedTelemetryDestination(BaseModel):
    """Confirmation that a destination was deleted."""

    id: str
    """
    Deprecated: Use `telemetry_destination_id` instead; `id` always has the same
    value. ID of the deleted destination (`tdst_...`).
    """

    telemetry_destination_id: str
    """ID of the deleted destination (`tdst_...`)."""

    type: Literal["telemetry_destination_deleted"]
