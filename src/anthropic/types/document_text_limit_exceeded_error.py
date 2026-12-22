from typing_extensions import Literal

from .._exceptions import BadRequestError
from .document_text_limit_exceeded_error_details import DocumentTextLimitExceededErrorDetails

__all__ = ["DocumentTextLimitExceededError"]


class DocumentTextLimitExceededError(BadRequestError):
    """
    The request's PDFs hold too much text, or its cited documents and web search results could be split into too many sentences. Send less text.
    """

    error_code: Literal["document_text_limit_exceeded"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: DocumentTextLimitExceededErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
