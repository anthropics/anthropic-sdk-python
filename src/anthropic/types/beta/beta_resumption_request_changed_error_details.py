from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaResumptionRequestChangedErrorDetails"]


class BetaResumptionRequestChangedErrorDetails(BaseModel):
    """
    The request differs from the paused request in a field that it must keep, or the blocks you appended are not the complete blocks returned before the pause. The message names the first field that differs. Send the same value, or the complete blocks.
    """

    error_code: Literal["resumption_request_changed"]
