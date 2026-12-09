from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_ip_allowlist_too_many_changes_error_details import BetaIPAllowlistTooManyChangesErrorDetails

__all__ = ["BetaIPAllowlistTooManyChangesError"]


class BetaIPAllowlistTooManyChangesError(BadRequestError):
    """The request adds and removes more ranges than one request can.

    Make the change over several requests.
    """

    error_code: Literal["ip_allowlist_too_many_changes"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaIPAllowlistTooManyChangesErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
