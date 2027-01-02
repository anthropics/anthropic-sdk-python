from typing_extensions import Literal

from ..._exceptions import ServiceUnavailableError
from .storage_not_ready_error_details import StorageNotReadyErrorDetails

__all__ = ["StorageNotReadyError"]


class StorageNotReadyError(ServiceUnavailableError):
    """This workspace's storage isn't ready.

    Try again in a minute. If it still isn't ready after 10 minutes, check its status under Storage destinations in the Claude Console, then contact your Anthropic account team.
    """

    error_code: Literal["storage_not_ready"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: StorageNotReadyErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
