from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaStorageCapacityReachedErrorDetails"]


class BetaStorageCapacityReachedErrorDetails(BaseModel):
    """Anthropic has no room for this External Storage at the moment.

    Contact your Anthropic account team.
    """

    error_code: Literal["storage_capacity_reached"]

    field: str
    """The request field at fault."""
