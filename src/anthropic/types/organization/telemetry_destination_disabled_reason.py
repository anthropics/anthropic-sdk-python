from typing import Union
from typing_extensions import Annotated, TypeAlias

from ..._models import UnionDiscriminator
from .telemetry_destination_disabled_reason_caller import TelemetryDestinationDisabledReasonCaller
from .telemetry_destination_disabled_reason_redirect import TelemetryDestinationDisabledReasonRedirect
from .telemetry_destination_disabled_reason_invalid_address import TelemetryDestinationDisabledReasonInvalidAddress
from .telemetry_destination_disabled_reason_sustained_failure import TelemetryDestinationDisabledReasonSustainedFailure

__all__ = ["TelemetryDestinationDisabledReason"]

TelemetryDestinationDisabledReason: TypeAlias = Annotated[
    Union[
        TelemetryDestinationDisabledReasonCaller,
        TelemetryDestinationDisabledReasonSustainedFailure,
        TelemetryDestinationDisabledReasonInvalidAddress,
        TelemetryDestinationDisabledReasonRedirect,
    ],
    UnionDiscriminator("type"),
]
"""
Why the destination is disabled: `caller` when a caller disabled it, or the reason the API disabled it automatically (`sustained_failure`, `invalid_address`, or `redirect`). Every automatic disable is reversible with an update that sets `state` to `enabled`. An update that sets `disabled` on a destination that is already disabled keeps its reason.
"""
