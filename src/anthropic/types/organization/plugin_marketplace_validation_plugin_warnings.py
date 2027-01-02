from typing import List

from ..._models import BaseModel
from .plugin_marketplace_validation_plugin_warning import PluginMarketplaceValidationPluginWarning

__all__ = ["PluginMarketplaceValidationPluginWarnings"]


class PluginMarketplaceValidationPluginWarnings(BaseModel):
    name: str
    """The plugin's name, as its entry in marketplace.json declares it."""

    warnings: List[PluginMarketplaceValidationPluginWarning]
    """The plugin's warnings."""
