from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BAAConfirmationRequiredErrorDetails"]


class BAAConfirmationRequiredErrorDetails(BaseModel):
    """
    The organization has a Business Associate Agreement (BAA), which does not cover Enterprise Frontier Safeguards, so the request changed nothing. Make the change in the Claude Console and confirm that no protected health information (PHI) will be sent to the Workspace.
    """

    error_code: Literal["baa_confirmation_required"]
