from typing import List
from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["MediaDownloadFailedErrorDetails"]


class MediaDownloadFailedErrorDetails(BaseModel):
    """
    One or more images or documents in the request could not be downloaded from their URLs, and trying again is not expected to help. Fix the URL of each block in `paths`, send its content another way, or remove it, then retry.
    """

    error_code: Literal["media_download_failed"]

    paths: List[str]
    """
    The position of every image or document block you sent that failed with this
    code, in the order you sent them, nested blocks included, such as
    `messages.0.content.1`, or `messages.0.content.1.content.0` for a block in a
    `tool_result` block.
    """
