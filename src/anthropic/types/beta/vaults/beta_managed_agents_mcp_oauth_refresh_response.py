from typing import Union, Optional
from typing_extensions import Annotated, TypeAlias

from ...._models import BaseModel, Sensitive, UnionDiscriminator
from .beta_managed_agents_token_endpoint_auth_none_response import BetaManagedAgentsTokenEndpointAuthNoneResponse
from .beta_managed_agents_token_endpoint_auth_post_response import BetaManagedAgentsTokenEndpointAuthPostResponse
from .beta_managed_agents_token_endpoint_auth_basic_response import BetaManagedAgentsTokenEndpointAuthBasicResponse

__all__ = ["BetaManagedAgentsMCPOAuthRefreshResponse", "TokenEndpointAuth"]

TokenEndpointAuth: TypeAlias = Annotated[
    Union[
        BetaManagedAgentsTokenEndpointAuthNoneResponse,
        BetaManagedAgentsTokenEndpointAuthBasicResponse,
        BetaManagedAgentsTokenEndpointAuthPostResponse,
    ],
    UnionDiscriminator("type"),
]


class BetaManagedAgentsMCPOAuthRefreshResponse(BaseModel):
    """OAuth refresh token configuration returned in credential responses."""

    client_id: str
    """The OAuth client ID used when refreshing the access token."""

    token_endpoint: Annotated[str, Sensitive()]
    """Token endpoint URL used to refresh the access token."""

    token_endpoint_auth: TokenEndpointAuth

    resource: Optional[str] = None
    """OAuth resource indicator."""

    scope: Optional[str] = None
    """OAuth scope for the refresh request."""
