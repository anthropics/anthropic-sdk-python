from typing_extensions import Literal

from ..._exceptions import BadRequestError
from .beta_resumption_token_required_error_details import BetaResumptionTokenRequiredErrorDetails

__all__ = ["BetaResumptionTokenRequiredError"]


class BetaResumptionTokenRequiredError(BadRequestError):
    """With `resumption` enabled, only a token can continue this response.

    Send the token from the paused response. If it has no token, start a new turn or disable `resumption`.
    """

    error_code: Literal["resumption_token_required"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaResumptionTokenRequiredErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
