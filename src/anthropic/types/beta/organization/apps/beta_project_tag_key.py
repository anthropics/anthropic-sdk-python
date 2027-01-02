from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["BetaProjectTagKey"]


class BetaProjectTagKey(BaseModel):
    """One tag key the organization defined in claude.ai."""

    id: str
    """ID of the tag key (prefixed `tkey_`)."""

    allow_any_value: bool
    """Whether a project can be given a value that is not on the key's list.

    If `true`, it can be given any valid value except the key's archived listed
    values. If `false`, it can be given only the key's active listed values.
    """

    allow_on_chats_and_sessions: bool
    """Whether the tag key is also allowed on chats and sessions.

    Always `false` while the key is archived.
    """

    archived_at: Optional[datetime] = None
    """
    RFC 3339 datetime at which the tag key was archived, or `null` while it is
    active.
    """

    created_at: datetime
    """RFC 3339 datetime at which the tag key was created."""

    key: str
    """The key's name, as it appears in a project's `tags`."""

    type: Literal["project_tag_key"]
    """Object type. Always `project_tag_key`."""
