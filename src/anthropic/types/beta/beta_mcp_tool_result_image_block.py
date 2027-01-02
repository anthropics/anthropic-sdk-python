from typing_extensions import Literal

from ..._models import BaseModel
from .beta_base64_image_source import BetaBase64ImageSource

__all__ = ["BetaMCPToolResultImageBlock"]


class BetaMCPToolResultImageBlock(BaseModel):
    """An image that an MCP tool returned.

    A `text` block takes the place of an image that is left out.
    """

    source: BetaBase64ImageSource
    """The image's media type and base64 data."""

    type: Literal["image"]
