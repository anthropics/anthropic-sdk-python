from typing import Optional
from datetime import datetime
from typing_extensions import Literal, Annotated

from ...._models import BaseModel, Sensitive
from .beta_managed_agents_mcp_oauth_refresh_response import BetaManagedAgentsMCPOAuthRefreshResponse

__all__ = ["BetaManagedAgentsMCPOAuthAuthResponse"]


class BetaManagedAgentsMCPOAuthAuthResponse(BaseModel):
    """OAuth credential details for an MCP server."""

    mcp_server_url: Annotated[str, Sensitive()]
    """URL of the MCP server this credential authenticates against."""

    type: Literal["mcp_oauth"]

    expires_at: Optional[datetime] = None
    """When the credential's access token expires, in RFC 3339.

    Absent if the expiry isn't known.
    """

    refresh: Optional[BetaManagedAgentsMCPOAuthRefreshResponse] = None
    """Refresh token configuration, if the credential supports token refresh."""
