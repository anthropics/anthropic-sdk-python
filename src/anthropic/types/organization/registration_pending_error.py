from typing_extensions import Literal

from ..._exceptions import ServiceUnavailableError
from .registration_pending_error_details import RegistrationPendingErrorDetails

__all__ = ["RegistrationPendingError"]


class RegistrationPendingError(ServiceUnavailableError):
    """The Plugin version was stored but is not yet usable in claude.ai.

    `plugin_id` and `plugin_version_id` identify what was stored.
    """

    error_code: Literal["registration_pending"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: RegistrationPendingErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
