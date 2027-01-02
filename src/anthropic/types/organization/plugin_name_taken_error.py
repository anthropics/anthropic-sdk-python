from typing_extensions import Literal

from ..._exceptions import ConflictError
from .plugin_name_taken_error_details import PluginNameTakenErrorDetails

__all__ = ["PluginNameTakenError"]


class PluginNameTakenError(ConflictError):
    """The marketplace already holds this name.

    `plugin_id` is the Plugin that holds it, and can be absent.
    """

    error_code: Literal["plugin_name_taken"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: PluginNameTakenErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
