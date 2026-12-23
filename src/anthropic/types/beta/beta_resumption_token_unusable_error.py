from typing_extensions import Literal

from ..._exceptions import BadRequestError
from .beta_resumption_token_unusable_error_details import BetaResumptionTokenUnusableErrorDetails

__all__ = ["BetaResumptionTokenUnusableError"]


class BetaResumptionTokenUnusableError(BadRequestError):
    """The request could not continue from `resumption.token`.

    To start a new turn, remove the token and the blocks you appended, or on a Thread, create a new Thread.
    """

    error_code: Literal["resumption_token_unusable"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaResumptionTokenUnusableErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
