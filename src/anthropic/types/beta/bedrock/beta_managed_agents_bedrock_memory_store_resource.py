from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsBedrockMemoryStoreResource"]


class BetaManagedAgentsBedrockMemoryStoreResource(BaseModel):
    """A memory store attached to an agent session on Amazon Bedrock.

    `name` and `description` are copied from the memory store when the session is created.
    """

    id: str
    """Unique identifier of the resource."""

    access: Literal["read_write", "read_only"]
    """Access mode for the store. `read_write` if the request didn't set it."""

    created_at: datetime
    """When the resource was created."""

    description: str
    """Description of the memory store when the session was created.

    Empty string when the store has none.
    """

    instructions: Optional[str] = None
    """Per-attachment guidance for the agent on how to use this store. Null if unset."""

    memory_store_id: str
    """ID of the attached memory store (`memstore_...`)."""

    name: str
    """Display name of the memory store when the session was created."""

    type: Literal["memory_store"]

    updated_at: datetime
    """When the resource was last updated."""
