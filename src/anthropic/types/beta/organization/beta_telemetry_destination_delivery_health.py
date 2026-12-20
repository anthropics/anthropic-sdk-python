from ...._models import BaseModel
from .beta_telemetry_destination_signal_delivery_health import BetaTelemetryDestinationSignalDeliveryHealth

__all__ = ["BetaTelemetryDestinationDeliveryHealth"]


class BetaTelemetryDestinationDeliveryHealth(BaseModel):
    """
    The most recent delivery results that the API records for a telemetry destination.

    Changes to the destination's configuration or state don't reset these fields. Changes to these fields don't change `updated_at`. The values can lag behind the latest deliveries.

    See the [OpenTelemetry export guide](https://platform.claude.com/docs/en/manage-claude/opentelemetry/api#delivery-and-health) to learn how the API delivers spans and when it disables a destination.
    """

    traces: BetaTelemetryDestinationSignalDeliveryHealth
    """The most recent results of the deliveries of spans to this destination."""
