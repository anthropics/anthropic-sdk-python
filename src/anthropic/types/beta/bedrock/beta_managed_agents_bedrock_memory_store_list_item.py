from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsBedrockMemoryStoreListItem"]


class BetaManagedAgentsBedrockMemoryStoreListItem(BaseModel):
    """A `memory_store` on Amazon Bedrock, as the list of memory stores returns it.

    This item has only these fields. To read the other fields, such as `description`, `metadata` and `backend`, retrieve the store by its `id`.
    """

    id: str
    """The unique ID of the memory store (`memstore_...`).

    Use it to attach the store to a session.
    """

    archived_at: Optional[datetime] = None
    """When the memory store was archived. Null if it hasn't been."""

    created_at: datetime
    """When the memory store was created."""

    created_by_me: bool
    """True when the caller that made this list request created the memory store.

    Otherwise false.
    """

    name: str
    """Human-readable name for the store."""

    resource_arn: Optional[str] = None
    """ARN of the memory store itself, not of an IAM role.

    It never changes. Null for a store that was created without one.
    """

    type: Literal["memory_store"]

    updated_at: datetime
    """When the memory store was last changed.

    Archiving the store sets it too, the first time only.
    """
