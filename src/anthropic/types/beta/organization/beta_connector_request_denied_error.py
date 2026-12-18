from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_connector_request_denied_error_details import BetaConnectorRequestDeniedErrorDetails

__all__ = ["BetaConnectorRequestDeniedError"]


class BetaConnectorRequestDeniedError(BadRequestError):
    """
    The Connector Request was denied and no member is waiting on it, so it cannot be approved. Enable the connector in claude.ai's settings, or remove any Connector Request Block and approve after a member asks again.
    """

    error_code: Literal["connector_request_denied"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaConnectorRequestDeniedErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
