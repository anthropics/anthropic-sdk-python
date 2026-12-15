from typing import List
from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaRepositoryWritableErrorDetails"]


class BetaRepositoryWritableErrorDetails(BaseModel):
    """
    An added entry of `read_only_repositories` names a repository that the Bundle grants write access to, and the request leaves `repositories` out.
    """

    error_code: Literal["repository_writable"]

    repositories: List[str]
    """Each such entry as sent, in the order sent."""
