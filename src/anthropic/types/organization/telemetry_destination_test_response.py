from typing_extensions import Literal

from ..._models import BaseModel
from .telemetry_destination_test_result import TelemetryDestinationTestResult

__all__ = ["TelemetryDestinationTestResponse"]


class TelemetryDestinationTestResponse(BaseModel):
    """The result of one test span sent to a destination."""

    result: TelemetryDestinationTestResult
    """
    How the test went: `success` when the destination answered with a 2xx status,
    else `failure` with the reason.
    """

    type: Literal["telemetry_destination_test"]
