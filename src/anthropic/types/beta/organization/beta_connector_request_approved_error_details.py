from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaConnectorRequestApprovedErrorDetails"]


class BetaConnectorRequestApprovedErrorDetails(BaseModel):
    """
    The Connector Request is already approved and no member is waiting on it, so it cannot be denied. Set a Connector Request Block if members should not be able to ask for the connector again.
    """

    error_code: Literal["connector_request_approved"]
