from __future__ import annotations

from typing import Union
from typing_extensions import TypeAlias

from .beta_user_profile_policy_attestation_definition_param import BetaUserProfilePolicyAttestationDefinitionParam
from .beta_user_profile_policy_attestation_list_match_param import BetaUserProfilePolicyAttestationListMatchParam

__all__ = ["BetaUserProfilePolicyAttestationParams"]

BetaUserProfilePolicyAttestationParams: TypeAlias = Union[
    BetaUserProfilePolicyAttestationListMatchParam, BetaUserProfilePolicyAttestationDefinitionParam
]
"""
A policy attestation to record and how the platform established it, discriminated by `type`: `list` or `policy`.
"""
