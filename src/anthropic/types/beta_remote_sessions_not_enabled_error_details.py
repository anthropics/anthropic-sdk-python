from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["BetaRemoteSessionsNotEnabledErrorDetails"]


class BetaRemoteSessionsNotEnabledErrorDetails(BaseModel):
    """Remote sessions are not enabled for the organization."""

    error_code: Literal["remote_sessions_not_enabled"]
