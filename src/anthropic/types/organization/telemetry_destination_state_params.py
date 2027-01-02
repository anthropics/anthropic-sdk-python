from __future__ import annotations

from typing import Union
from typing_extensions import TypeAlias

from .telemetry_destination_state_enabled_params import TelemetryDestinationStateEnabledParams
from .telemetry_destination_state_disabled_params import TelemetryDestinationStateDisabledParams

__all__ = ["TelemetryDestinationStateParams"]

TelemetryDestinationStateParams: TypeAlias = Union[
    TelemetryDestinationStateEnabledParams, TelemetryDestinationStateDisabledParams
]
"""The state to set on a telemetry destination, by `type` alone.

A caller can't set the `reason` of a disabled state. Only the API sets it.
"""
