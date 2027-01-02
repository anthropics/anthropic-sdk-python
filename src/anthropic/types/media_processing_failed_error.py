from typing_extensions import Literal

from .._exceptions import BadRequestError
from .media_processing_failed_error_details import MediaProcessingFailedErrorDetails

__all__ = ["MediaProcessingFailedError"]


class MediaProcessingFailedError(BadRequestError):
    """
    The content of one or more images or documents in the request is corrupt, is not the kind of file that the block takes, or cannot be rendered. Replace or remove each block in `paths`, then retry. Token counting stops at the first PDF that fails, and then lists only that block.
    """

    error_code: Literal["media_processing_failed"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: MediaProcessingFailedErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
