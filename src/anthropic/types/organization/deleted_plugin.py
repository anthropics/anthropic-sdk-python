from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["DeletedPlugin"]


class DeletedPlugin(BaseModel):
    id: str
    """Deprecated: Use `plugin_id` instead; `id` always has the same value.

    The deleted Plugin's ID.
    """

    plugin_id: str
    """The deleted Plugin's ID."""

    type: Literal["plugin_deleted"]
    """Always `plugin_deleted`."""
