from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaResumptionTokenRequiredErrorDetails"]


class BetaResumptionTokenRequiredErrorDetails(BaseModel):
    """With `resumption` enabled, only a token can continue this response.

    Send the token from the paused response. If it has no token, start a new turn or disable `resumption`.
    """

    error_code: Literal["resumption_token_required"]
