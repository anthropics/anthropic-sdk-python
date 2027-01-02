from typing_extensions import Literal

from ..._exceptions import OverloadedError
from .beta_resumption_token_check_unavailable_error_details import BetaResumptionTokenCheckUnavailableErrorDetails

__all__ = ["BetaResumptionTokenCheckUnavailableError"]


class BetaResumptionTokenCheckUnavailableError(OverloadedError):
    """The server cannot check `resumption.token`, for a temporary reason.

    The token stays usable. Send the same request again.
    """

    error_code: Literal["resumption_token_check_unavailable"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaResumptionTokenCheckUnavailableErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
