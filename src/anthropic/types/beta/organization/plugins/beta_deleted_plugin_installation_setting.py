from typing_extensions import Literal

from ....._models import BaseModel
from ..beta_plugin_installation_target import BetaPluginInstallationTarget

__all__ = ["BetaDeletedPluginInstallationSetting"]


class BetaDeletedPluginInstallationSetting(BaseModel):
    """
    Confirmation that one target's installation setting was removed, naming
    the Plugin and the target in place of an ID.
    """

    plugin_id: str
    """The Plugin's ID."""

    target: BetaPluginInstallationTarget
    """Whose setting was removed."""

    type: Literal["plugin_installation_setting_deleted"]
    """Always `plugin_installation_setting_deleted`."""
