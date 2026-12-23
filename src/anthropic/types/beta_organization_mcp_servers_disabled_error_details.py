from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["BetaOrganizationMCPServersDisabledErrorDetails"]


class BetaOrganizationMCPServersDisabledErrorDetails(BaseModel):
    """
    An admin of the organization has turned off MCP servers in the Console, so the request cannot use `mcp_servers`.
    """

    error_code: Literal["organization_mcp_servers_disabled"]
