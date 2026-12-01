from typing_extensions import Literal

from ..._exceptions import BadRequestError
from .beta_too_many_report_groups_error_details import BetaTooManyReportGroupsErrorDetails

__all__ = ["BetaTooManyReportGroupsError"]


class BetaTooManyReportGroupsError(BadRequestError):
    """A day in the report has usage in more groups than the report can return.

    The error message names the endpoint to use instead.
    """

    error_code: Literal["too_many_report_groups"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaTooManyReportGroupsErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
