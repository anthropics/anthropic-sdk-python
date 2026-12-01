from typing import Dict, Optional
from datetime import datetime
from typing_extensions import Literal

from ...._models import BaseModel
from .beta_managed_agents_caller_identity import BetaManagedAgentsCallerIdentity
from .beta_managed_agents_managed_memory_store_backend import BetaManagedAgentsManagedMemoryStoreBackend

__all__ = ["BetaManagedAgentsBedrockMemoryStore"]


class BetaManagedAgentsBedrockMemoryStore(BaseModel):
    """A `memory_store` on Amazon Bedrock: a named container for agent memories.

    Attach a store to a session via `resources[]`.
    """

    id: str
    """The unique ID of the memory store (`memstore_...`).

    Use it to attach the store to a session.
    """

    archived_at: Optional[datetime] = None
    """When the memory store was archived. Null if it hasn't been."""

    backend: BetaManagedAgentsManagedMemoryStoreBackend
    """Where the store's memories are kept. It never changes."""

    created_at: datetime
    """When the memory store was created."""

    created_by: Optional[BetaManagedAgentsCallerIdentity] = None
    """The caller that created the memory store. Null when no creator was recorded."""

    description: str
    """Free-text description of what the store contains. Empty string when unset."""

    metadata: Dict[str, str]
    """Key-value pairs for your own use."""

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
