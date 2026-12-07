from typing_extensions import Literal, Annotated

from ..._models import BaseModel, Sensitive

__all__ = ["BetaManagedAgentsMCPServerURLDefinition"]


class BetaManagedAgentsMCPServerURLDefinition(BaseModel):
    """URL-based MCP server connection as returned in API responses."""

    name: str

    type: Literal["url"]

    url: Annotated[str, Sensitive()]
