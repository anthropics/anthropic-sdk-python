from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaResumptionUnavailable"]


class BetaResumptionUnavailable(BaseModel):
    """This stop has no token."""

    type: Literal["unavailable"]
