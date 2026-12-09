from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["StorageNotReadyErrorDetails"]


class StorageNotReadyErrorDetails(BaseModel):
    """This workspace's storage isn't ready.

    Try again in a minute. If it still isn't ready after 10 minutes, check its status under Storage destinations in the Claude Console, then contact your Anthropic account team.
    """

    error_code: Literal["storage_not_ready"]
