from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["InviteDeleteResponse"]


class InviteDeleteResponse(BaseModel):
    id: str
    """Deprecated: Use `invite_id` instead; `id` always has the same value.

    ID of the Invite.
    """

    invite_id: str
    """ID of the Invite."""

    type: Literal["invite_deleted"]
    """Deleted object type.

    For Invites, this is always `"invite_deleted"`.
    """
