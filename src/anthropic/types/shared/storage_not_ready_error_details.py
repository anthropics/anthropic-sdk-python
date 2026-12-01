from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["StorageNotReadyErrorDetails"]


class StorageNotReadyErrorDetails(BaseModel):
    """This workspace isn't ready yet: it's still being connected to its storage.

    Try again in a few minutes.
    """

    error_code: Literal["storage_not_ready"]
