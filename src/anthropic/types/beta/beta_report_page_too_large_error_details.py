from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaReportPageTooLargeErrorDetails"]


class BetaReportPageTooLargeErrorDetails(BaseModel):
    """The requested page of the report has more usage than one page can hold.

    Send a lower `limit` and page through the rest.
    """

    error_code: Literal["report_page_too_large"]
