from datetime import datetime
from typing_extensions import Literal

from ....._models import BaseModel
from ..beta_plugin_installation_target import BetaPluginInstallationTarget
from ..beta_plugin_installation_preference import BetaPluginInstallationPreference

__all__ = ["BetaPluginInstallationSetting"]


class BetaPluginInstallationSetting(BaseModel):
    """The installation setting an organization-owned Plugin holds for one
    target.

    It has no ID of its own: it is addressed by the Plugin's ID and the
    target.
    """

    created_at: datetime
    """When the target was first given a setting for this Plugin."""

    installation_preference: BetaPluginInstallationPreference
    """The setting the target holds for this Plugin.

    One of `required`, `auto_install`, `available`, `not_available`; a value this
    API does not yet name is returned as stored.
    """

    plugin_id: str
    """The Plugin's ID."""

    target: BetaPluginInstallationTarget
    """
    Whose setting this is: `organization` (the Plugin's own organization-wide
    setting) or `rbac_group` (one RBAC Group's own setting).
    """

    type: Literal["plugin_installation_setting"]
    """Always `plugin_installation_setting`."""

    updated_at: datetime
    """When its setting last changed."""
