from ...._models import BaseModel

__all__ = ["BetaPluginMarketplaceValidationPluginErrorObject"]


class BetaPluginMarketplaceValidationPluginErrorObject(BaseModel):
    error: str
    """Why the plugin would be skipped by a synchronization."""

    error_code: str
    """A stable identifier for the reason — the value to branch on.

    For these codes, try the same request again later:
    `marketplace_host_rate_limited`, `marketplace_host_server_error`,
    `marketplace_host_timeout`, `marketplace_host_unreachable`,
    `marketplace_repo_access_denied`,
    `marketplace_sync_transient_fetch_budget_exhausted`. Any other code usually
    means something to fix, which `error` describes. More codes may be added.
    """

    name: str
    """The plugin's name, as its entry in marketplace.json declares it."""
