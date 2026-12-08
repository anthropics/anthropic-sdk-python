from typing_extensions import Literal, Annotated

from ...._models import BaseModel, Sensitive

__all__ = ["BetaManagedAgentsStaticBearerAuthResponse"]


class BetaManagedAgentsStaticBearerAuthResponse(BaseModel):
    """Static bearer token credential details for an MCP server."""

    mcp_server_url: Annotated[str, Sensitive()]
    """URL of the MCP server this credential authenticates against."""

    type: Literal["static_bearer"]
