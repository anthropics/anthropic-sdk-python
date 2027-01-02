from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaDeletedConnectorRequestBlock"]


class BetaDeletedConnectorRequestBlock(BaseModel):
    directory_connector_id: str
    """The directory connector whose block was removed (prefixed `mcpd_`)."""

    type: Literal["connector_request_block_deleted"]
    """Object type. Always `connector_request_block_deleted`."""
