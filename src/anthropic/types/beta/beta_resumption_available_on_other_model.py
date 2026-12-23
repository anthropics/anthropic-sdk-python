from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaResumptionAvailableOnOtherModel"]


class BetaResumptionAvailableOnOtherModel(BaseModel):
    """This refusal has a token for another model."""

    token: str
    """Opaque token that lets another model take over the turn.

    Send the request again with `model` set to a permitted fallback target of the
    model that refused, without `fallbacks`, and with `resumption` set to
    `{"type": "enabled", "token": "..."}`, using this value as the token. To
    continue the turn, end `messages` in all of the complete blocks of the turn. To
    start again, send none of them. The token expires 5 minutes after the refusal.
    """

    type: Literal["available_on_other_model"]
