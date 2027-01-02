from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_too_many_connector_requests_error_details import BetaTooManyConnectorRequestsErrorDetails

__all__ = ["BetaTooManyConnectorRequestsError"]


class BetaTooManyConnectorRequestsError(BadRequestError):
    """
    There are more connector requests than this endpoint can read in one call, and retrying will not help. The message says which filter, if any, narrows the call.
    """

    error_code: Literal["too_many_connector_requests"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaTooManyConnectorRequestsErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
