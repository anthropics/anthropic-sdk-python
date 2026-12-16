from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_storage_capacity_reached_error_details import BetaStorageCapacityReachedErrorDetails

__all__ = ["BetaStorageCapacityReachedError"]


class BetaStorageCapacityReachedError(BadRequestError):
    """Anthropic has no room for this External Storage at the moment.

    Contact your Anthropic account team.
    """

    error_code: Literal["storage_capacity_reached"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaStorageCapacityReachedErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
