from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["BetaMCPServerNameInvalidErrorDetails"]


class BetaMCPServerNameInvalidErrorDetails(BaseModel):
    """
    The model does not accept the name of an MCP server that the request names, in `mcp_servers` or in an `mcp_tool_use` block. Rename the server everywhere the request names it, then retry.
    """

    error_code: Literal["mcp_server_name_invalid"]
