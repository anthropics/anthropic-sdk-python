from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaIPAllowlistEnforcementDisabled"]


class BetaIPAllowlistEnforcementDisabled(BaseModel):
    """The organization's allowlist is not enforced."""

    type: Literal["disabled"]
