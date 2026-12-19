from __future__ import annotations

from typing import Union
from typing_extensions import TypeAlias

from .telemetry_destination_workspaces_all_params import TelemetryDestinationWorkspacesAllParams
from .telemetry_destination_workspaces_exclude_params import TelemetryDestinationWorkspacesExcludeParams
from .telemetry_destination_workspaces_include_params import TelemetryDestinationWorkspacesIncludeParams

__all__ = ["TelemetryDestinationWorkspacesParams"]

TelemetryDestinationWorkspacesParams: TypeAlias = Union[
    TelemetryDestinationWorkspacesAllParams,
    TelemetryDestinationWorkspacesIncludeParams,
    TelemetryDestinationWorkspacesExcludeParams,
]
"""
Which of the organization's workspaces a telemetry destination covers, as a create or update request sets it.
"""
