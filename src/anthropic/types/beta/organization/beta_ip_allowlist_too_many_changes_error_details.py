from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaIPAllowlistTooManyChangesErrorDetails"]


class BetaIPAllowlistTooManyChangesErrorDetails(BaseModel):
    """The request adds and removes more ranges than one request can.

    Make the change over several requests.
    """

    added: int
    """The number of ranges the request adds."""

    error_code: Literal["ip_allowlist_too_many_changes"]

    max_changes: int
    """The most changes one request can make."""

    removed: int
    """The number of ranges the request removes."""
