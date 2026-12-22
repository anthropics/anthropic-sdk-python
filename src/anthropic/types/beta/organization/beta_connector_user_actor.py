from typing import Optional
from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaConnectorUserActor"]


class BetaConnectorUserActor(BaseModel):
    """
    A member of the organization, by identity only: their user ID, name and
    email address.
    """

    email_address: Optional[str] = None
    """The member's email address; null if the account was deleted."""

    name: Optional[str] = None
    """The member's full name; null if not set or the account was deleted."""

    type: Literal["user_actor"]
    """Actor type. Always `user_actor`."""

    user_id: str
    """Tagged ID of the user (`user_` prefix)."""
