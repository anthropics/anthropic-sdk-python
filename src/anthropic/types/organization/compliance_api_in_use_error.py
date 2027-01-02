from typing_extensions import Literal

from ..._exceptions import BadRequestError
from .compliance_api_in_use_error_details import ComplianceAPIInUseErrorDetails

__all__ = ["ComplianceAPIInUseError"]


class ComplianceAPIInUseError(BadRequestError):
    """
    The Compliance API can't be disabled because the organization has a feature that requires it. The error message says which feature. For help, contact Anthropic support.
    """

    error_code: Literal["compliance_api_in_use"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: ComplianceAPIInUseErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
