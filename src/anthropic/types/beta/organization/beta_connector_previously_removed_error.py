from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_connector_previously_removed_error_details import BetaConnectorPreviouslyRemovedErrorDetails

__all__ = ["BetaConnectorPreviouslyRemovedError"]


class BetaConnectorPreviouslyRemovedError(BadRequestError):
    """
    The organization enabled this connector earlier and has since removed it, and only an owner in claude.ai can enable it again, which approves the Connector Request.
    """

    error_code: Literal["connector_previously_removed"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaConnectorPreviouslyRemovedErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
