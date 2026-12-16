from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaTooManyConnectorsErrorDetails"]


class BetaTooManyConnectorsErrorDetails(BaseModel):
    """
    The organization has more connectors than this endpoint can list or, with the `enabled` filter, more connector tool restrictions than it can filter by, and retrying will not help. The message says whether listing without `enabled` will.
    """

    error_code: Literal["too_many_connectors"]
