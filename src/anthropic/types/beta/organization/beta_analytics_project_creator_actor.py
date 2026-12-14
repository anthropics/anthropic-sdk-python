from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaAnalyticsProjectCreatorActor"]


class BetaAnalyticsProjectCreatorActor(BaseModel):
    """
    The user who created the project, identified by user ID and email
    address.
    """

    email_address: str
    """Email address of the user"""

    type: Literal["user_actor"]
    """Actor type. Always `user_actor`."""

    user_id: str
    """Tagged user identifier (e.g. `user_...`)"""
