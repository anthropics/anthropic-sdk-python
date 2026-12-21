from typing_extensions import Literal

from ...._exceptions import BadRequestError
from .beta_domain_limit_exceeded_error_details import BetaDomainLimitExceededErrorDetails

__all__ = ["BetaDomainLimitExceededError"]


class BetaDomainLimitExceededError(BadRequestError):
    """The Bundle holds as many Bundle Domains as it can. Only a create returns this."""

    error_code: Literal["domain_limit_exceeded"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaDomainLimitExceededErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
