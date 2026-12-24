from typing import List
from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaRepositoryNotAvailableErrorDetails"]


class BetaRepositoryNotAvailableErrorDetails(BaseModel):
    """An added entry names nothing available to the organization."""

    error_code: Literal["repository_not_available"]

    repositories: List[str]
    """Each such entry as sent, in the order sent."""
