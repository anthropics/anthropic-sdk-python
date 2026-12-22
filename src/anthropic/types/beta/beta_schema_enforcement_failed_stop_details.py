from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaSchemaEnforcementFailedStopDetails"]


class BetaSchemaEnforcementFailedStopDetails(BaseModel):
    """The model's output didn't match your schema."""

    type: Literal["schema_enforcement_failed"]
