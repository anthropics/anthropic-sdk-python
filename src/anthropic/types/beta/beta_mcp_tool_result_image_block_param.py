from __future__ import annotations

from typing import Optional
from typing_extensions import Literal, Required, TypedDict

from .beta_base64_image_source_param import BetaBase64ImageSourceParam
from .beta_image_transformations_param import BetaImageTransformationsParam

__all__ = ["BetaMCPToolResultImageBlockParam"]


class BetaMCPToolResultImageBlockParam(TypedDict, total=False):
    """An image from an MCP tool's result, sent back from an earlier response."""

    source: Required[BetaBase64ImageSourceParam]
    """The image's media type and base64 data."""

    type: Required[Literal["image"]]

    transformations: Optional[BetaImageTransformationsParam]
    """
    Configures the transformations the server applies to this image before the model
    observes it.
    """
