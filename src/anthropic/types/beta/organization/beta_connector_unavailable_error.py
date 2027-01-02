from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_connector_unavailable_error_details import BetaConnectorUnavailableErrorDetails

__all__ = ["BetaConnectorUnavailableError"]


class BetaConnectorUnavailableError(BadRequestError):
    """
    The connector cannot be enabled for the organization, through this API or in claude.ai: for example, the connector directory no longer lists it or does not offer it to the organization. Deny the Connector Request so that the members waiting on it are answered.
    """

    error_code: Literal["connector_unavailable"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaConnectorUnavailableErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
