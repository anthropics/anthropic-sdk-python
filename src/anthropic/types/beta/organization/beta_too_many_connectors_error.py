from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_too_many_connectors_error_details import BetaTooManyConnectorsErrorDetails

__all__ = ["BetaTooManyConnectorsError"]


class BetaTooManyConnectorsError(BadRequestError):
    """
    The organization has more connectors than this endpoint can list or, with the `enabled` filter, more connector tool restrictions than it can filter by, and retrying will not help. The message says whether listing without `enabled` will.
    """

    error_code: Literal["too_many_connectors"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaTooManyConnectorsErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
