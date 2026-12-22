from typing import List
from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaRepositoryReadOnlyErrorDetails"]


class BetaRepositoryReadOnlyErrorDetails(BaseModel):
    """
    An added entry of `repositories` would raise read-only access that the Bundle grants, and the request leaves `read_only_repositories` out.
    """

    error_code: Literal["repository_read_only"]

    repositories: List[str]
    """Each such entry as sent, in the order sent."""
