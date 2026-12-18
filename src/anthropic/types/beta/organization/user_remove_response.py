from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["UserRemoveResponse"]


class UserRemoveResponse(BaseModel):
    id: str
    """Deprecated: Use `user_id` instead; `id` always has the same value.

    ID of the User.
    """

    type: Literal["user_deleted"]
    """Deleted object type.

    For Users, this is always `"user_deleted"`.
    """

    user_id: str
    """ID of the User."""
