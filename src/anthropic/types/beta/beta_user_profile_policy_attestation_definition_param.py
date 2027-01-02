from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaUserProfilePolicyAttestationDefinitionParam"]


class BetaUserProfilePolicyAttestationDefinitionParam(TypedDict, total=False):
    """The platform itself applied the definition in the attestation key's policy.

    Only platforms that Anthropic has approved to apply the definition themselves may use this type. Others use `list`.
    """

    type: Required[Literal["policy"]]
