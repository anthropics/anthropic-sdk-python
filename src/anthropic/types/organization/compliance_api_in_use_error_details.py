from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["ComplianceAPIInUseErrorDetails"]


class ComplianceAPIInUseErrorDetails(BaseModel):
    """
    The Compliance API can't be disabled because the organization has a feature that requires it. The error message says which feature. For help, contact Anthropic support.
    """

    error_code: Literal["compliance_api_in_use"]
