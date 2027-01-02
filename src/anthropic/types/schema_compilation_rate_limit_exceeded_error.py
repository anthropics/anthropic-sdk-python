from typing_extensions import Literal

from .._exceptions import RateLimitError
from .schema_compilation_rate_limit_exceeded_error_details import SchemaCompilationRateLimitExceededErrorDetails

__all__ = ["SchemaCompilationRateLimitExceededError"]


class SchemaCompilationRateLimitExceededError(RateLimitError):
    """
    The request's JSON schemas can't be compiled now, usually because the organization reached its schema compilation limit. Retry after the time in the `retry-after` header.
    """

    error_code: Literal["schema_compilation_rate_limit_exceeded"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: SchemaCompilationRateLimitExceededErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
