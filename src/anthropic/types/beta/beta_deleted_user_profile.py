from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaDeletedUserProfile"]


class BetaDeletedUserProfile(BaseModel):
    id: str
    """Deprecated: Use `user_profile_id` instead; `id` always has the same value.

    Identifier of the deleted user profile, prefixed `uprof_`.
    """

    type: Literal["user_profile_deleted"]
    """Object type. Always `user_profile_deleted`."""

    user_profile_id: str
    """Identifier of the deleted user profile, prefixed `uprof_`."""
