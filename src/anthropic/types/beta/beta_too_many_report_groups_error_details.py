from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaTooManyReportGroupsErrorDetails"]


class BetaTooManyReportGroupsErrorDetails(BaseModel):
    """A day in the report has usage in more groups than the report can return.

    The error message names the endpoint to use instead.
    """

    error_code: Literal["too_many_report_groups"]
