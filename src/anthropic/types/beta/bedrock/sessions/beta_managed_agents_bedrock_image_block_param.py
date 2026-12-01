from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

from ...sessions.beta_managed_agents_base64_image_source_param import BetaManagedAgentsBase64ImageSourceParam

__all__ = ["BetaManagedAgentsBedrockImageBlockParam"]


class BetaManagedAgentsBedrockImageBlockParam(TypedDict, total=False):
    """Image content, specified directly as base64 data.

    Amazon Bedrock does not take an image by URL or by file ID.
    """

    source: Required[BetaManagedAgentsBase64ImageSourceParam]
    """The source of the image data."""

    type: Required[Literal["image"]]
