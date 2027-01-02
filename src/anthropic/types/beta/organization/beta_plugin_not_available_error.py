from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_plugin_not_available_error_details import BetaPluginNotAvailableErrorDetails

__all__ = ["BetaPluginNotAvailableError"]


class BetaPluginNotAvailableError(BadRequestError):
    """The update adds a Plugin that is not available to the organization."""

    error_code: Literal["plugin_not_available"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaPluginNotAvailableErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
