from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_connector_requires_setup_error_details import BetaConnectorRequiresSetupErrorDetails

__all__ = ["BetaConnectorRequiresSetupError"]


class BetaConnectorRequiresSetupError(BadRequestError):
    """
    Enabling the connector needs input that only claude.ai's settings can take, so it cannot be enabled through this API. An owner who enables it in claude.ai approves the Connector Request.
    """

    error_code: Literal["connector_requires_setup"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaConnectorRequiresSetupErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
