from typing import List
from typing_extensions import Literal

from ...._models import BaseModel
from .beta_ip_allowlist_enforcement import BetaIPAllowlistEnforcement

__all__ = ["BetaIPAllowlist"]


class BetaIPAllowlist(BaseModel):
    """The organization's IP allowlist."""

    enforcement: BetaIPAllowlistEnforcement
    """Whether the list is enforced.

    Read-only: turn enforcement on or off in the organization's settings.
    """

    ip_ranges: List[str]
    """The allowed ranges in CIDR notation, sorted by their text."""

    ip_ranges_version: str
    """An opaque version of `ip_ranges`.

    Send it with a replace, so that the replace cannot overwrite a change made since
    this read.
    """

    type: Literal["ip_allowlist"]
