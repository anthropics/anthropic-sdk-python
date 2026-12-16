from typing import List
from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["MediaProcessingFailedErrorDetails"]


class MediaProcessingFailedErrorDetails(BaseModel):
    """
    The content of one or more images or documents in the request is corrupt, is not the kind of file that the block takes, or cannot be rendered. Replace or remove each block in `paths`, then retry. Token counting stops at the first PDF that fails, and then lists only that block.
    """

    error_code: Literal["media_processing_failed"]

    paths: List[str]
    """
    The position of every image or document block you sent that failed with this
    code, in the order you sent them, nested blocks included, such as
    `messages.0.content.1`, or `messages.0.content.1.content.0` for a block in a
    `tool_result` block.
    """
