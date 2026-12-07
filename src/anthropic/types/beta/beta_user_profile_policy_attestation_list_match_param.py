from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaUserProfilePolicyAttestationListMatchParam"]


class BetaUserProfilePolicyAttestationListMatchParam(TypedDict, total=False):
    """
    The platform found the end customer in a version of the attestation key's eligibility list.
    """

    eligibility_list_id: Required[str]
    """
    ID of the version of the attestation key's eligibility list in which the
    platform found the end customer, prefixed `elst_`.
    """

    type: Required[Literal["list"]]
