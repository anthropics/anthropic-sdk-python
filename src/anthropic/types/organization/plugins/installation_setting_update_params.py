from __future__ import annotations

from typing_extensions import Required, TypedDict

from ..plugin_installation_preference import PluginInstallationPreference

__all__ = ["InstallationSettingUpdateParams"]


class InstallationSettingUpdateParams(TypedDict, total=False):
    plugin_id: Required[str]
    """ID of the Plugin (prefixed `plugin_`)."""

    installation_preference: Required[PluginInstallationPreference]
    """
    The installation setting the target is to hold for this Plugin: one of
    `required`, `auto_install`, `available`, `not_available`.
    """
