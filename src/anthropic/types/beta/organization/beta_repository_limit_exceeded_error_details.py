from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaRepositoryLimitExceededErrorDetails"]


class BetaRepositoryLimitExceededErrorDetails(BaseModel):
    """
    The update adds an entry, and the request or the Bundle would hold more than the limit.
    """

    error_code: Literal["repository_limit_exceeded"]
