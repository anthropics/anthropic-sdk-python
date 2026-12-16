from typing_extensions import Literal, Annotated

from ..._models import BaseModel, Sensitive

__all__ = ["BetaTunnelToken"]


class BetaTunnelToken(BaseModel):
    """A tunnel's connector token."""

    id: str
    """Stable identifier for the current token value.

    Changes when the token is rotated.
    """

    tunnel_token: Annotated[str, Sensitive()]
    """The connector token used to run the tunnel. Treat as a credential."""

    type: Literal["tunnel_token"]
