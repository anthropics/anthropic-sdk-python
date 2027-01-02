from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaDomainReadOnlyErrorDetails"]


class BetaDomainReadOnlyErrorDetails(BaseModel):
    """The Bundle Domain is read-only."""

    error_code: Literal["domain_read_only"]
