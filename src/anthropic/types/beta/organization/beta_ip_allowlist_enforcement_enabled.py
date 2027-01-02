from typing_extensions import Literal

from ...._models import BaseModel
from .beta_ip_allowlist_admin_access import BetaIPAllowlistAdminAccess

__all__ = ["BetaIPAllowlistEnforcementEnabled"]


class BetaIPAllowlistEnforcementEnabled(BaseModel):
    """The organization's allowlist is enforced."""

    admin_access: BetaIPAllowlistAdminAccess
    """
    Whether people who manage the list may open its settings page from an address
    outside it, where that page is available. This does not exempt API keys.
    """

    type: Literal["enabled"]
