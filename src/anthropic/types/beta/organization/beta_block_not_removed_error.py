from typing_extensions import Literal

from ...._exceptions import ServiceUnavailableError
from .beta_block_not_removed_error_details import BetaBlockNotRemovedErrorDetails

__all__ = ["BetaBlockNotRemovedError"]


class BetaBlockNotRemovedError(ServiceUnavailableError):
    """
    The connector was enabled and the Connector Request approved, but its Connector Request Block could not be removed. Repeat the request, or delete the block, to finish.
    """

    error_code: Literal["block_not_removed"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaBlockNotRemovedErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
