from __future__ import annotations

from typing import List
from typing_extensions import Required, TypedDict

from ....anthropic_beta_param import AnthropicBetaParam
from ..beta_plugin_installation_preference import BetaPluginInstallationPreference

__all__ = ["InstallationSettingUpdateParams"]


class InstallationSettingUpdateParams(TypedDict, total=False):
    plugin_id: Required[str]
    """ID of the Plugin (prefixed `plugin_`)."""

    installation_preference: Required[BetaPluginInstallationPreference]
    """
    The installation setting the target is to hold for this Plugin: one of
    `required`, `auto_install`, `available`, `not_available`.
    """

    betas: List[AnthropicBetaParam]
    """Optional header to specify the beta version(s) you want to use."""
