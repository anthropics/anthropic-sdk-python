from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaConnectorRequestDeniedErrorDetails"]


class BetaConnectorRequestDeniedErrorDetails(BaseModel):
    """
    The Connector Request was denied and no member is waiting on it, so it cannot be approved. Enable the connector in claude.ai's settings, or remove any Connector Request Block and approve after a member asks again.
    """

    error_code: Literal["connector_request_denied"]
