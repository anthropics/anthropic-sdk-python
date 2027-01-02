from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaResumptionTokenInvalidErrorDetails"]


class BetaResumptionTokenInvalidErrorDetails(BaseModel):
    """`resumption.token` is malformed or was not issued by Anthropic.

    Send the token from the paused response, unchanged.
    """

    error_code: Literal["resumption_token_invalid"]
