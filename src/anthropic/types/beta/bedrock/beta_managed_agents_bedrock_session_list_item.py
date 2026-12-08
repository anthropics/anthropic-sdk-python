from typing import List, Optional
from datetime import datetime
from typing_extensions import Literal

from ...._models import BaseModel
from .beta_managed_agents_bedrock_session_list_item_agent import BetaManagedAgentsBedrockSessionListItemAgent
from .beta_managed_agents_bedrock_session_list_item_usage import BetaManagedAgentsBedrockSessionListItemUsage
from .beta_managed_agents_bedrock_session_list_item_memory_store_resource import (
    BetaManagedAgentsBedrockSessionListItemMemoryStoreResource,
)

__all__ = ["BetaManagedAgentsBedrockSessionListItem"]


class BetaManagedAgentsBedrockSessionListItem(BaseModel):
    """A Managed Agents `session` on Amazon Bedrock, as the list of sessions returns it.

    This type has only these fields. Of a session's resources, a list shows only the memory stores, each as its type tag and two IDs. To read the other fields, such as `metadata`, `stats`, the full `agent` and every resource in full, retrieve the session by its `id`.
    """

    id: str
    """Unique identifier of the session."""

    agent: BetaManagedAgentsBedrockSessionListItemAgent
    """The ID and the version of the agent that the session was created from.

    Retrieve the session to read its copy of the agent.
    """

    archived_at: Optional[datetime] = None
    """When the session was archived. Null if not archived."""

    created_at: datetime
    """When the session was created."""

    created_by_me: bool
    """True when the caller that made this list request created the session.

    Otherwise false.
    """

    resource_arn: Optional[str] = None
    """ARN of the session itself, not of an IAM role.

    It never changes. Null for a session that was created without one.
    """

    resources: List[BetaManagedAgentsBedrockSessionListItemMemoryStoreResource]
    """The session's memory store resources, each as its type tag and two IDs.

    A list shows no other kind of resource: a session whose resources are all of
    other kinds has an empty list here. Retrieve the session to read every resource
    in full.
    """

    status: Literal["rescheduling", "running", "idle", "terminated"]
    """Current status of the session.

    - `rescheduling` - Transient error occurred, retrying automatically.
    - `running` - Agent is actively executing.
    - `idle` - Agent is waiting for input, including user messages or tool
      confirmations. Sessions start in idle.
    - `terminated` - Session has ended, either due to an error or completion.
    """

    title: Optional[str] = None
    """Human-readable session title. Null until set."""

    type: Literal["session"]

    updated_at: datetime
    """When the session was last updated."""

    usage: Optional[BetaManagedAgentsBedrockSessionListItemUsage] = None
    """Cumulative token usage for the session.

    A list returns only `input_tokens` and `output_tokens`.
    """
