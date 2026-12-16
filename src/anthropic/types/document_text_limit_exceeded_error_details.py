from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["DocumentTextLimitExceededErrorDetails"]


class DocumentTextLimitExceededErrorDetails(BaseModel):
    """
    The request's PDFs hold too much text, or its cited documents and web search results could be split into too many sentences. Send less text.
    """

    error_code: Literal["document_text_limit_exceeded"]
