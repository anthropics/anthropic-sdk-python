from typing_extensions import Literal

from .._exceptions import PermissionDeniedError
from .beta_organization_mcp_servers_disabled_error_details import BetaOrganizationMCPServersDisabledErrorDetails

__all__ = ["BetaOrganizationMCPServersDisabledError"]


class BetaOrganizationMCPServersDisabledError(PermissionDeniedError):
    """
    An admin of the organization has turned off MCP servers in the Console, so the request cannot use `mcp_servers`.
    """

    error_code: Literal["organization_mcp_servers_disabled"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaOrganizationMCPServersDisabledErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
