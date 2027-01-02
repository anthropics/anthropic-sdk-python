from typing_extensions import Literal

from .._exceptions import BadRequestError
from .media_download_failed_error_details import MediaDownloadFailedErrorDetails

__all__ = ["MediaDownloadFailedError"]


class MediaDownloadFailedError(BadRequestError):
    """
    One or more images or documents in the request could not be downloaded from their URLs, and trying again is not expected to help. Fix the URL of each block in `paths`, send its content another way, or remove it, then retry.
    """

    error_code: Literal["media_download_failed"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: MediaDownloadFailedErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
