from typing_extensions import Literal

from ...._exceptions import ServiceUnavailableError
from .beta_block_not_recorded_error_details import BetaBlockNotRecordedErrorDetails

__all__ = ["BetaBlockNotRecordedError"]


class BetaBlockNotRecordedError(ServiceUnavailableError):
    """
    The members waiting on the connector were denied, but the Connector Request Block could not be recorded. Repeat the request to finish.
    """

    error_code: Literal["block_not_recorded"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaBlockNotRecordedErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
