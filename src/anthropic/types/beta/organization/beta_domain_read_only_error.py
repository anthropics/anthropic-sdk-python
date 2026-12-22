from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_domain_read_only_error_details import BetaDomainReadOnlyErrorDetails

__all__ = ["BetaDomainReadOnlyError"]


class BetaDomainReadOnlyError(BadRequestError):
    """The Bundle Domain is read-only."""

    error_code: Literal["domain_read_only"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaDomainReadOnlyErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
