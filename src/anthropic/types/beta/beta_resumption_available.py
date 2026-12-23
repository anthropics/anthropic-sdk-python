from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaResumptionAvailable"]


class BetaResumptionAvailable(BaseModel):
    """This stop has a token."""

    token: str
    """Opaque token that continues the turn.

    Send the request again with the response's content at the end of `messages` in
    an `assistant` message, and `resumption` set to
    `{"type": "enabled", "token": "..."}`, using this value as the token.

    Store the token and send it back unchanged, within 24 hours. It can be far
    larger than the rest of the response, and its size and encoding can change.
    """

    type: Literal["available"]
