from datetime import datetime
from typing_extensions import Literal

from ...._models import BaseModel
from .beta_directory_connector import BetaDirectoryConnector

__all__ = ["BetaConnectorRequestBlock"]


class BetaConnectorRequestBlock(BaseModel):
    """Stops the organization's members from asking for one directory connector.

    It has
    no ID of its own and is addressed by `directory_connector.id`.
    """

    created_at: datetime
    """RFC 3339 datetime string: when the block was last set.

    Setting a block through this API when one is already present does not change it,
    and an owner who declines the connector with a block again in claude.ai moves
    it.
    """

    directory_connector: BetaDirectoryConnector
    """The blocked directory connector.

    When the connector directory does not show the listing to the organization, only
    `id` is set.
    """

    type: Literal["connector_request_block"]
    """Object type. Always `connector_request_block`."""
