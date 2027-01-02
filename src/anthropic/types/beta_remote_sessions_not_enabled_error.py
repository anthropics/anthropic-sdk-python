from typing_extensions import Literal

from .._exceptions import PermissionDeniedError
from .beta_remote_sessions_not_enabled_error_details import BetaRemoteSessionsNotEnabledErrorDetails

__all__ = ["BetaRemoteSessionsNotEnabledError"]


class BetaRemoteSessionsNotEnabledError(PermissionDeniedError):
    """Remote sessions are not enabled for the organization."""

    error_code: Literal["remote_sessions_not_enabled"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaRemoteSessionsNotEnabledErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
