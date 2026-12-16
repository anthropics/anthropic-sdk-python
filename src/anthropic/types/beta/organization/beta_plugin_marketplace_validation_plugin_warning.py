from ...._models import BaseModel

__all__ = ["BetaPluginMarketplaceValidationPluginWarning"]


class BetaPluginMarketplaceValidationPluginWarning(BaseModel):
    error_code: str
    """A stable identifier for the kind of warning.

    `message` says what to do, if anything. More codes may be added.
    """

    message: str
    """What the warning is about, such as what would be left out and why."""
