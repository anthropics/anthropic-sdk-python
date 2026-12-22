from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaDomainLimitExceededErrorDetails"]


class BetaDomainLimitExceededErrorDetails(BaseModel):
    """The Bundle holds as many Bundle Domains as it can. Only a create returns this."""

    error_code: Literal["domain_limit_exceeded"]
