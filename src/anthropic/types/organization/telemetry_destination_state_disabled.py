from typing_extensions import Literal

from ..._models import BaseModel
from .telemetry_destination_disabled_reason import TelemetryDestinationDisabledReason

__all__ = ["TelemetryDestinationStateDisabled"]


class TelemetryDestinationStateDisabled(BaseModel):
    """The API doesn't deliver anything to the telemetry destination.

    Spans produced while it is disabled aren't delivered later.
    """

    reason: TelemetryDestinationDisabledReason
    """Whether a caller or the API disabled the destination and, when the API did, why.

    Read-only.
    """

    type: Literal["disabled"]
