from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaUserProfilePolicyAttestationUnspecified"]


class BetaUserProfilePolicyAttestationUnspecified(BaseModel):
    """The attestation was recorded without saying how it was established."""

    type: Literal["unspecified"]
