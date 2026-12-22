from typing_extensions import Literal

from ..._exceptions import BadRequestError
from .beta_resumption_token_invalid_error_details import BetaResumptionTokenInvalidErrorDetails

__all__ = ["BetaResumptionTokenInvalidError"]


class BetaResumptionTokenInvalidError(BadRequestError):
    """`resumption.token` is malformed or was not issued by Anthropic.

    Send the token from the paused response, unchanged.
    """

    error_code: Literal["resumption_token_invalid"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaResumptionTokenInvalidErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
