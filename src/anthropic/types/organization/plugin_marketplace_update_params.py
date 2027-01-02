from __future__ import annotations

from typing_extensions import Required, TypedDict

from .plugin_installation_preference import PluginInstallationPreference

__all__ = ["PluginMarketplaceUpdateParams"]


class PluginMarketplaceUpdateParams(TypedDict, total=False):
    default_installation_preference: Required[PluginInstallationPreference]
    """
    The organization-wide installation setting every Plugin in the marketplace
    without one of its own gets: one of `required`, `auto_install`, `available`,
    `not_available`. Once set it can be changed but not removed.
    """
