from typing_extensions import Literal

from ..._exceptions import BadRequestError
from .baa_confirmation_required_error_details import BAAConfirmationRequiredErrorDetails

__all__ = ["BAAConfirmationRequiredError"]


class BAAConfirmationRequiredError(BadRequestError):
    """
    The organization has a Business Associate Agreement (BAA), which does not cover Enterprise Frontier Safeguards, so the request changed nothing. Make the change in the Claude Console and confirm that no protected health information (PHI) will be sent to the Workspace.
    """

    error_code: Literal["baa_confirmation_required"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BAAConfirmationRequiredErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
