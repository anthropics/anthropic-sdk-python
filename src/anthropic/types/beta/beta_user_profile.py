from typing import Dict, List, Optional
from datetime import datetime
from typing_extensions import Literal

from ..._models import BaseModel
from .beta_user_profile_programs import BetaUserProfilePrograms
from .beta_user_profile_enforcement_action import BetaUserProfileEnforcementAction
from .beta_user_profile_enforcement_status import BetaUserProfileEnforcementStatus
from .beta_user_profile_policy_attestation import BetaUserProfilePolicyAttestation
from .beta_user_profile_external_user_details import BetaUserProfileExternalUserDetails

__all__ = ["BetaUserProfile"]


class BetaUserProfile(BaseModel):
    """
    A record of an entity that the platform serves through the API, such as an end-user of the platform's product or a company that the platform resells Claude access to.

    A Messages, Message Batches or token counting request can send a profile's `id` in the `anthropic-user-profile-id` header to attribute the request to that entity.
    """

    id: str
    """Unique identifier for this user profile, prefixed `uprof_`."""

    access_type: Literal["application", "passthrough"]
    """
    How the platform uses the API for this entity: `application` (default) or
    `passthrough`. Absent under the legacy `user-profiles-2026-03-24` beta header.

    - `application` - The user profile represents an individual end-user of a
      product that the platform builds on the API. New profiles get this value by
      default.
    - `passthrough` - The user profile represents a company that the platform
      resells Claude access to.
    """

    created_at: datetime
    """When this user profile was created, in RFC 3339 format."""

    enforcement_actions: List[BetaUserProfileEnforcementAction]
    """The enforcement actions open on this profile; empty when none is open.

    Absent under the `user-profiles-2026-09-04` and earlier beta headers.
    """

    enforcement_status: BetaUserProfileEnforcementStatus
    """
    Anthropic's enforcement status of this profile, from its open enforcement
    actions and any identity check under review, by the first rule that applies:
    `banned` while any open action is a `ban`; `pending` while a restriction that an
    identity check can clear is open, the end user has submitted that check,
    Anthropic's review of it has not ended, and no open action's `reason` is
    `account_compromise`; `restricted` while any action is open; `unrestricted`
    while none is. Absent under the `user-profiles-2026-09-04` and earlier beta
    headers.
    """

    external_user_details: BetaUserProfileExternalUserDetails
    """
    Details about the entity this profile represents, as the platform states them;
    not verified by Anthropic. Every field is present, `null` until the platform
    supplies a value. Absent under the legacy `user-profiles-2026-03-24` and
    `user-profiles-2026-08-18` beta headers, which serve `reference_id` as the
    top-level `external_id` and, under `user-profiles-2026-08-18`, `onboarded_at` as
    `external_user_onboarded_at`.
    """

    metadata: Dict[str, str]
    """Arbitrary key-value metadata.

    Maximum 16 pairs, keys up to 64 chars, values up to 512 chars.
    """

    name: Optional[str] = None
    """Real-world name of the entity this profile represents (company or individual).

    For a company the platform resells Claude access to (`access_type`
    `passthrough`) this is that company's name. `null` until the platform supplies
    one.
    """

    policy_attestations: Dict[str, BetaUserProfilePolicyAttestation]
    """
    Policy attestations recorded on this profile, keyed by attestation key (for
    example `efs_edc_20261119`). Each value says how the platform established the
    attestation. Send the `platform-efs-attestation-2026-11-05` beta header to read
    these; without that header this can be `{}` whatever the profile holds.
    """

    programs: BetaUserProfilePrograms
    """
    The profile's standing in each Anthropic program, such as the Cyber Verification
    Program. Present when the request sends no user-profiles beta header; absent
    under the `user-profiles-2026-09-04` and earlier beta headers, which serve
    `trust_grants` instead.
    """

    type: Literal["user_profile"]
    """Object type. Always `user_profile`."""

    updated_at: datetime
    """When this user profile was last modified, in RFC 3339 format.

    It normally also updates shortly after Anthropic gives the profile an approval
    or withdraws one. Other changes to the statuses that Anthropic reports do not
    always update it, so read the status itself rather than watching this timestamp.
    """
