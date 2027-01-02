from __future__ import annotations

from typing import List
from typing_extensions import Required, TypedDict

from ...anthropic_beta_param import AnthropicBetaParam
from .beta_plugin_installation_preference import BetaPluginInstallationPreference

__all__ = ["PluginMarketplaceUpdateParams"]


class PluginMarketplaceUpdateParams(TypedDict, total=False):
    default_installation_preference: Required[BetaPluginInstallationPreference]
    """
    The organization-wide installation setting every Plugin in the marketplace
    without one of its own gets: one of `required`, `auto_install`, `available`,
    `not_available`. Once set it can be changed but not removed.
    """

    betas: List[AnthropicBetaParam]
    """Optional header to specify the beta version(s) you want to use."""
