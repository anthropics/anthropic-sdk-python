from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaIPAllowlistAdminAccessAnyAddress"]


class BetaIPAllowlistAdminAccessAnyAddress(BaseModel):
    """People who manage the list may open its settings page from any address."""

    type: Literal["any_address"]
