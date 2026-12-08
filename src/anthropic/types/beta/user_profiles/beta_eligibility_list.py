from datetime import datetime
from typing_extensions import Literal

from ...._models import BaseModel
from .beta_eligibility_list_file import BetaEligibilityListFile

__all__ = ["BetaEligibilityList"]


class BetaEligibilityList(BaseModel):
    """
    One version of an eligibility list: the organizations that Anthropic has determined meet the definition in one of its policies. Each version is complete, is one file, and never changes.
    """

    id: str
    """Unique identifier for this version, prefixed `elst_`.

    Each version of a list has a new one.
    """

    created_at: datetime
    """When Anthropic published this version, in RFC 3339 format."""

    file: BetaEligibilityListFile
    """The length and hash of this version's file, for checking a downloaded copy."""

    policy: str
    """The policy attestation key that names this version's list."""

    type: Literal["eligibility_list"]
    """Object type. Always `eligibility_list`."""
