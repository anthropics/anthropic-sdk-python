from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaUserProfilePolicyAttestationListMatch"]


class BetaUserProfilePolicyAttestationListMatch(BaseModel):
    """
    The platform found the end customer in a version of the attestation key's eligibility list.
    """

    eligibility_list_id: str
    """
    ID of the version of the attestation key's eligibility list in which the
    platform found the end customer, prefixed `elst_`.
    """

    type: Literal["list"]
