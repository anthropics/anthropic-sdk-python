from __future__ import annotations

from typing import Union
from typing_extensions import TypeAlias

from ...sessions.beta_managed_agents_base64_document_source_param import BetaManagedAgentsBase64DocumentSourceParam
from ...sessions.beta_managed_agents_plain_text_document_source_param import (
    BetaManagedAgentsPlainTextDocumentSourceParam,
)

__all__ = ["BetaManagedAgentsBedrockDocumentSourceParam"]

BetaManagedAgentsBedrockDocumentSourceParam: TypeAlias = Union[
    BetaManagedAgentsBase64DocumentSourceParam, BetaManagedAgentsPlainTextDocumentSourceParam
]
"""Union type for document source variants on Amazon Bedrock."""
