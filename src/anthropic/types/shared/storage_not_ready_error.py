from typing_extensions import Literal

from ..._exceptions import ServiceUnavailableError
from .storage_not_ready_error_details import StorageNotReadyErrorDetails

__all__ = ["StorageNotReadyError"]


class StorageNotReadyError(ServiceUnavailableError):
    """This workspace isn't ready yet: it's still being connected to its storage.

    Try again in a few minutes.
    """

    error_code: Literal["storage_not_ready"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: StorageNotReadyErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
