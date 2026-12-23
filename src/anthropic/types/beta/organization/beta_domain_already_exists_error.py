from typing_extensions import Literal

from ...._exceptions import ConflictError
from .beta_domain_already_exists_error_details import BetaDomainAlreadyExistsErrorDetails

__all__ = ["BetaDomainAlreadyExistsError"]


class BetaDomainAlreadyExistsError(ConflictError):
    """Another Bundle Domain of the Bundle has the same `match` and `action`."""

    error_code: Literal["domain_already_exists"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaDomainAlreadyExistsErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
