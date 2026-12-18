from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["SchemaCompilationRateLimitExceededErrorDetails"]


class SchemaCompilationRateLimitExceededErrorDetails(BaseModel):
    """
    The request's JSON schemas can't be compiled now, usually because the organization reached its schema compilation limit. Retry after the time in the `retry-after` header.
    """

    error_code: Literal["schema_compilation_rate_limit_exceeded"]
