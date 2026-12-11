from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_plugin_limit_exceeded_error_details import BetaPluginLimitExceededErrorDetails

__all__ = ["BetaPluginLimitExceededError"]


class BetaPluginLimitExceededError(BadRequestError):
    """
    The update adds an entry, and the list would hold more distinct entries than the limit.
    """

    error_code: Literal["plugin_limit_exceeded"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaPluginLimitExceededErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
