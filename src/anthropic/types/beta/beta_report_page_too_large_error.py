from typing_extensions import Literal

from ..._exceptions import BadRequestError
from .beta_report_page_too_large_error_details import BetaReportPageTooLargeErrorDetails

__all__ = ["BetaReportPageTooLargeError"]


class BetaReportPageTooLargeError(BadRequestError):
    """The requested page of the report has more usage than one page can hold.

    Send a lower `limit` and page through the rest.
    """

    error_code: Literal["report_page_too_large"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaReportPageTooLargeErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
