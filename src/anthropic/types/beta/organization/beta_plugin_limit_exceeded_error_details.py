from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaPluginLimitExceededErrorDetails"]


class BetaPluginLimitExceededErrorDetails(BaseModel):
    """
    The update adds an entry, and the list would hold more distinct entries than the limit.
    """

    error_code: Literal["plugin_limit_exceeded"]
