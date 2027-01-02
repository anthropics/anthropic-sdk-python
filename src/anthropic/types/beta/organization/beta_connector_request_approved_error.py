from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_connector_request_approved_error_details import BetaConnectorRequestApprovedErrorDetails

__all__ = ["BetaConnectorRequestApprovedError"]


class BetaConnectorRequestApprovedError(BadRequestError):
    """
    The Connector Request is already approved and no member is waiting on it, so it cannot be denied. Set a Connector Request Block if members should not be able to ask for the connector again.
    """

    error_code: Literal["connector_request_approved"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaConnectorRequestApprovedErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
