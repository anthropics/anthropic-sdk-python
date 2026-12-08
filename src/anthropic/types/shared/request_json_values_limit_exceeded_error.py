from typing_extensions import Literal

from ..._exceptions import BadRequestError
from .request_json_values_limit_exceeded_error_details import RequestJSONValuesLimitExceededErrorDetails

__all__ = ["RequestJSONValuesLimitExceededError"]


class RequestJSONValuesLimitExceededError(BadRequestError):
    """The request body holds more JSON values than the limit.

    Each string, number, boolean, null, array and object counts, at any depth; object keys do not. Send a request with fewer values.
    """

    error_code: Literal["request_json_values_limit_exceeded"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: RequestJSONValuesLimitExceededErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
