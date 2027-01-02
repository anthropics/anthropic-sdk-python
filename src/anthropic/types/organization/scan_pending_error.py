from typing_extensions import Literal

from ..._exceptions import ConflictError
from .scan_pending_error_details import ScanPendingErrorDetails

__all__ = ["ScanPendingError"]


class ScanPendingError(ConflictError):
    """The content scan of the version in `plugin_version_id` is still running.

    Retry once the scan finishes.
    """

    error_code: Literal["scan_pending"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: ScanPendingErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
