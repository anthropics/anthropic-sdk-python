from typing_extensions import Literal

from ...._models import BaseModel
from ..plugin_installation_target import PluginInstallationTarget

__all__ = ["DeletedPluginInstallationSetting"]


class DeletedPluginInstallationSetting(BaseModel):
    """
    Confirmation that one target's installation setting was removed, naming
    the Plugin and the target in place of an ID.
    """

    plugin_id: str
    """The Plugin's ID."""

    target: PluginInstallationTarget
    """Whose setting was removed."""

    type: Literal["plugin_installation_setting_deleted"]
    """Always `plugin_installation_setting_deleted`."""
