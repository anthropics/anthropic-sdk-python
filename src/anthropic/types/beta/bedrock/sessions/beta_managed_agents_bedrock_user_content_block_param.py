from __future__ import annotations

from typing import Union
from typing_extensions import TypeAlias

from .beta_managed_agents_bedrock_image_block_param import BetaManagedAgentsBedrockImageBlockParam
from ...sessions.beta_managed_agents_text_block_param import BetaManagedAgentsTextBlockParam
from .beta_managed_agents_bedrock_document_block_param import BetaManagedAgentsBedrockDocumentBlockParam

__all__ = ["BetaManagedAgentsBedrockUserContentBlockParam"]

BetaManagedAgentsBedrockUserContentBlockParam: TypeAlias = Union[
    BetaManagedAgentsTextBlockParam, BetaManagedAgentsBedrockImageBlockParam, BetaManagedAgentsBedrockDocumentBlockParam
]
"""Content block in a user message. Can be `text`, `image`, or `document`."""
