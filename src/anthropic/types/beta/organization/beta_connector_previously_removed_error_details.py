from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaConnectorPreviouslyRemovedErrorDetails"]


class BetaConnectorPreviouslyRemovedErrorDetails(BaseModel):
    """
    The organization enabled this connector earlier and has since removed it, and only an owner in claude.ai can enable it again, which approves the Connector Request.
    """

    error_code: Literal["connector_previously_removed"]
