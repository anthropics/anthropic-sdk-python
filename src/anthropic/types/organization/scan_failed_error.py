from typing_extensions import Literal

from ..._exceptions import BadRequestError
from .scan_failed_error_details import ScanFailedErrorDetails

__all__ = ["ScanFailedError"]


class ScanFailedError(BadRequestError):
    """
    The version in `plugin_version_id` did not pass its content scan, so it cannot be served.
    """

    error_code: Literal["scan_failed"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: ScanFailedErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
