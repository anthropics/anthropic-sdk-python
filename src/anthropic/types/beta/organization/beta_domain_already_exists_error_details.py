from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaDomainAlreadyExistsErrorDetails"]


class BetaDomainAlreadyExistsErrorDetails(BaseModel):
    """Another Bundle Domain of the Bundle has the same `match` and `action`."""

    domain_id: str
    """That Bundle Domain's identifier, starting with `apr_`."""

    error_code: Literal["domain_already_exists"]
