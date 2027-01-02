from typing_extensions import Literal

from .._exceptions import BadRequestError
from .beta_mcp_server_name_invalid_error_details import BetaMCPServerNameInvalidErrorDetails

__all__ = ["BetaMCPServerNameInvalidError"]


class BetaMCPServerNameInvalidError(BadRequestError):
    """
    The model does not accept the name of an MCP server that the request names, in `mcp_servers` or in an `mcp_tool_use` block. Rename the server everywhere the request names it, then retry.
    """

    error_code: Literal["mcp_server_name_invalid"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaMCPServerNameInvalidErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
