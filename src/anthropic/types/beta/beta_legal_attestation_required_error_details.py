from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaLegalAttestationRequiredErrorDetails"]


class BetaLegalAttestationRequiredErrorDetails(BaseModel):
    """
    The organization must accept legal terms each time it enables a connector, which only a signed-in owner can do, so the connector cannot be enabled through this API. An owner who enables it in claude.ai approves the Connector Request.
    """

    error_code: Literal["legal_attestation_required"]
