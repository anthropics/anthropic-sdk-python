from typing import List
from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaRepositoryReadOnlyErrorDetails"]


class BetaRepositoryReadOnlyErrorDetails(BaseModel):
    """An added entry would raise read-only access that the Bundle grants.

    Read-only access is changed in claude.ai.
    """

    error_code: Literal["repository_read_only"]

    repositories: List[str]
    """Each such entry as sent, in the order sent."""
