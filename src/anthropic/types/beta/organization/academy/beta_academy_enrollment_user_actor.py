from typing import Optional
from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["BetaAcademyEnrollmentUserActor"]


class BetaAcademyEnrollmentUserActor(BaseModel):
    """The member whose enrollment this is."""

    email_address: Optional[str] = None
    """The member's email address; null if they have no verified one."""

    type: Literal["user_actor"]

    user_id: str
    """Tagged ID of the user (`user_` prefix)."""
