from typing import Union
from typing_extensions import Annotated, TypeAlias

from ..._models import UnionDiscriminator
from .beta_user_profile_policy_attestation_definition import BetaUserProfilePolicyAttestationDefinition
from .beta_user_profile_policy_attestation_list_match import BetaUserProfilePolicyAttestationListMatch
from .beta_user_profile_policy_attestation_unspecified import BetaUserProfilePolicyAttestationUnspecified

__all__ = ["BetaUserProfilePolicyAttestation"]

BetaUserProfilePolicyAttestation: TypeAlias = Annotated[
    Union[
        BetaUserProfilePolicyAttestationListMatch,
        BetaUserProfilePolicyAttestationDefinition,
        BetaUserProfilePolicyAttestationUnspecified,
    ],
    UnionDiscriminator("type"),
]
"""
A recorded policy attestation and how the platform established it, discriminated by `type`: `list`, `policy` or `unspecified`. Treat a `type` you do not recognize as `unspecified`; more may be added.
"""
