from __future__ import annotations

from typing import Optional
from typing_extensions import Literal, Required, TypedDict

from .beta_managed_agents_bedrock_document_source_param import BetaManagedAgentsBedrockDocumentSourceParam

__all__ = ["BetaManagedAgentsBedrockDocumentBlockParam"]


class BetaManagedAgentsBedrockDocumentBlockParam(TypedDict, total=False):
    """Document content, specified directly as base64 data or as text.

    Amazon Bedrock does not take a document by URL or by file ID. A base64 document must be a PDF, with `media_type` set to `application/pdf`.
    """

    source: Required[BetaManagedAgentsBedrockDocumentSourceParam]
    """The source of the document data."""

    type: Required[Literal["document"]]

    context: Optional[str]
    """Additional context about the document for the model."""

    title: Optional[str]
    """The title of the document."""
