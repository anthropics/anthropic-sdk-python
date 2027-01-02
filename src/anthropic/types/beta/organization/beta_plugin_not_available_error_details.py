from typing import List
from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaPluginNotAvailableErrorDetails"]


class BetaPluginNotAvailableErrorDetails(BaseModel):
    """The update adds a Plugin that is not available to the organization."""

    error_code: Literal["plugin_not_available"]

    plugin_ids: List[str]
    """
    Each identifier of the request that names no Plugin available to the
    organization, in the order sent.
    """
