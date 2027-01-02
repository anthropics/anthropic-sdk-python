from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaResumptionTokenCheckUnavailableErrorDetails"]


class BetaResumptionTokenCheckUnavailableErrorDetails(BaseModel):
    """The server cannot check `resumption.token`, for a temporary reason.

    The token stays usable. Send the same request again.
    """

    error_code: Literal["resumption_token_check_unavailable"]
