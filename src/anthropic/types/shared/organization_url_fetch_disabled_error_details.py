from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["OrganizationURLFetchDisabledErrorDetails"]


class OrganizationURLFetchDisabledErrorDetails(BaseModel):
    """
    Anthropic has turned off URL image and document sources, the `web_fetch` tool and `mcp_servers` for the organization, so the request cannot use them.
    """

    error_code: Literal["organization_url_fetch_disabled"]
