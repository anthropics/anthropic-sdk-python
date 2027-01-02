from typing import Optional
from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaDirectoryConnector"]


class BetaDirectoryConnector(BaseModel):
    """
    A connector's listing in the connector directory, embedded to identify a
    Connector Request, a Connector Request Block or the listing a Connector was added
    from. Not a resource of this API.
    """

    id: str
    """Tagged ID of the directory listing (`mcpd_` prefix).

    The same for every organization; distinct from the `mcpsrv_` ID an
    organization's enabled connector has.
    """

    description: Optional[str] = None
    """
    The listing's one-line description; null when the listing gives none, or once
    delisted.
    """

    directory_url: Optional[str] = None
    """
    The listing's page in the connector directory on claude.ai; null when the
    listing has no page yet, or once delisted.
    """

    name: Optional[str] = None
    """
    The listing's display name as members see it; when the directory no longer lists
    the connector, the name it last gave it, or null.
    """

    type: Literal["directory_connector"]
    """Object type. Always `directory_connector`."""

    url: Optional[str] = None
    """
    The origin (scheme://host[:port]) of the server's URL, never its path or query;
    null when the listing has no fixed URL (none, or one chosen at enable time), or
    once delisted.
    """
