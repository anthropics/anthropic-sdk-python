from datetime import datetime
from typing_extensions import Literal

from ....._models import BaseModel
from ..beta_plugin_share_target import BetaPluginShareTarget

__all__ = ["BetaPluginShare"]


class BetaPluginShare(BaseModel):
    """One share the owner of a member-owned Plugin has given.

    Shares are
    read-only in this API and have no ID of their own. The Plugin's `owner` is
    the member who gave the share.
    """

    granted_at: datetime
    """
    When the share was given; a share whose role is later changed in claude.ai is
    re-granted and carries the time of that change.
    """

    plugin_id: str
    """The Plugin's ID."""

    target: BetaPluginShareTarget
    """
    Who the Plugin is shared with: `organization` (every member), `rbac_group` (one
    RBAC Group), or `organization_member` (one member).
    """

    type: Literal["plugin_share"]
    """Always `plugin_share`."""
