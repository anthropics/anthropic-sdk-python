from typing_extensions import Literal

from ..._exceptions import BadRequestError
from .beta_legal_attestation_required_error_details import BetaLegalAttestationRequiredErrorDetails

__all__ = ["BetaLegalAttestationRequiredError"]


class BetaLegalAttestationRequiredError(BadRequestError):
    """
    The organization must accept legal terms each time it enables a connector, which only a signed-in owner can do, so the connector cannot be enabled through this API. An owner who enables it in claude.ai approves the Connector Request.
    """

    error_code: Literal["legal_attestation_required"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaLegalAttestationRequiredErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
