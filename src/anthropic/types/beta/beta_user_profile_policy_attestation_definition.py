from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaUserProfilePolicyAttestationDefinition"]


class BetaUserProfilePolicyAttestationDefinition(BaseModel):
    """The platform itself applied the definition in the attestation key's policy.

    Only platforms that Anthropic has approved to apply the definition themselves may use this type. Others use `list`.
    """

    type: Literal["policy"]
