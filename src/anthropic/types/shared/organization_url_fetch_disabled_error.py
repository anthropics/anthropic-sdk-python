from typing_extensions import Literal

from ..._exceptions import BadRequestError
from .organization_url_fetch_disabled_error_details import OrganizationURLFetchDisabledErrorDetails

__all__ = ["OrganizationURLFetchDisabledError"]


class OrganizationURLFetchDisabledError(BadRequestError):
    """
    Anthropic has turned off URL image and document sources, the `web_fetch` tool and `mcp_servers` for the organization, so the request cannot use them.
    """

    error_code: Literal["organization_url_fetch_disabled"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: OrganizationURLFetchDisabledErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
