from ..._models import BaseModel

__all__ = ["PluginMarketplaceValidationPluginWarning"]


class PluginMarketplaceValidationPluginWarning(BaseModel):
    error_code: str
    """A stable identifier for the kind of warning."""

    message: str
    """What the warning is about, such as what would be left out and why."""
