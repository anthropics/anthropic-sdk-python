from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ....._models import BaseModel
from ..beta_managed_agents_caller_identity import BetaManagedAgentsCallerIdentity
from .beta_managed_agents_bedrock_memory_actor import BetaManagedAgentsBedrockMemoryActor
from ...memory_stores.beta_managed_agents_memory_version_operation import BetaManagedAgentsMemoryVersionOperation

__all__ = ["BetaManagedAgentsBedrockMemoryVersion"]


class BetaManagedAgentsBedrockMemoryVersion(BaseModel):
    """
    One entry in a memory's history on Amazon Bedrock, recording a single change and who made it.

    Every change to a memory adds one version, whether it came through the API or through a memory tool. Retrieving a redacted version succeeds, with `content`, `path`, `content_size_bytes`, and `content_sha256` set to `null`. Check `redacted_at` to find out whether a version was redacted.
    """

    id: str
    """Unique identifier for this version (a `memver_...` value)."""

    content: Optional[str] = None
    """The memory's UTF-8 text content as of this version.

    `null` when `view=basic`, when `operation` is `deleted`, or when redacted.
    """

    content_sha256: Optional[str] = None
    """Lowercase hex SHA-256 digest of `content` as of this version (64 characters).

    `null` when `operation` is `deleted` or when redacted.
    """

    content_size_bytes: Optional[int] = None
    """Size of `content` in bytes as of this version.

    `null` when `operation` is `deleted` or when redacted.
    """

    created_at: datetime
    """When this version was written."""

    created_by: BetaManagedAgentsBedrockMemoryActor
    """Who made this change to the memory.

    Redacting the version doesn't change this field.
    """

    memory_id: str
    """The ID of the memory that this version belongs to (`mem_...`).

    It stays valid as a filter after the memory is deleted.
    """

    memory_store_id: str
    """ID of the memory store this version belongs to (a `memstore_...` value)."""

    operation: BetaManagedAgentsMemoryVersionOperation
    """The kind of change this version records: `created`, `modified`, or `deleted`."""

    path: Optional[str] = None
    """The memory's path at the time of this write. `null` when redacted."""

    redacted_at: Optional[datetime] = None
    """When the version was redacted, or `null` if it hasn't been."""

    redacted_by: Optional[BetaManagedAgentsCallerIdentity] = None
    """The caller that redacted this version, or `null` if it has not been redacted.

    Never a session: no memory tool redacts.
    """

    type: Literal["memory_version"]
