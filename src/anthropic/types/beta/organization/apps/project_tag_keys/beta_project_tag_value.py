from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ......_models import BaseModel

__all__ = ["BetaProjectTagValue"]


class BetaProjectTagValue(BaseModel):
    """One of a tag key's listed values."""

    archived_at: Optional[datetime] = None
    """
    RFC 3339 datetime at which the value was archived, or `null` while it is active.
    """

    created_at: datetime
    """
    RFC 3339 datetime at which the tag key first had this value, whether it was
    added to the list or set on a project.
    """

    project_tag_key_id: str
    """ID of the tag key the value belongs to (prefixed `tkey_`)."""

    type: Literal["project_tag_value"]
    """Object type. Always `project_tag_value`."""

    value: str
    """The value's text.

    Unique within its tag key and matched exactly, including letter case.
    """
