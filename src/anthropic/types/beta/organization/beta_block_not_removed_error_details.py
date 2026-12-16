from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaBlockNotRemovedErrorDetails"]


class BetaBlockNotRemovedErrorDetails(BaseModel):
    """
    The connector was enabled and the Connector Request approved, but its Connector Request Block could not be removed. Repeat the request, or delete the block, to finish.
    """

    error_code: Literal["block_not_removed"]
