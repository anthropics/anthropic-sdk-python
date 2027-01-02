from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["RequestJSONValuesLimitExceededErrorDetails"]


class RequestJSONValuesLimitExceededErrorDetails(BaseModel):
    """The request body holds more JSON values than the limit.

    Each string, number, boolean, null, array and object counts, at any depth; object keys do not. Send a request with fewer values.
    """

    error_code: Literal["request_json_values_limit_exceeded"]
