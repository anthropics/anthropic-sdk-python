from typing import Union
from typing_extensions import Annotated, TypeAlias

from ..._models import UnionDiscriminator
from .telemetry_destination_test_failure import TelemetryDestinationTestFailure
from .telemetry_destination_test_success import TelemetryDestinationTestSuccess

__all__ = ["TelemetryDestinationTestResult"]

TelemetryDestinationTestResult: TypeAlias = Annotated[
    Union[TelemetryDestinationTestSuccess, TelemetryDestinationTestFailure], UnionDiscriminator("type")
]
"""The outcome of a test: `success`, or `failure` with the reason."""
