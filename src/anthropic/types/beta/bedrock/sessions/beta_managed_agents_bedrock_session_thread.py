from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ....._models import BaseModel
from ..beta_managed_agents_bedrock_session_thread_agent import BetaManagedAgentsBedrockSessionThreadAgent
from ...sessions.beta_managed_agents_session_thread_stats import BetaManagedAgentsSessionThreadStats
from ...sessions.beta_managed_agents_session_thread_usage import BetaManagedAgentsSessionThreadUsage
from ...sessions.beta_managed_agents_session_thread_status import BetaManagedAgentsSessionThreadStatus

__all__ = ["BetaManagedAgentsBedrockSessionThread"]


class BetaManagedAgentsBedrockSessionThread(BaseModel):
    """An execution thread within a `session` on Amazon Bedrock.

    Each session has one primary thread plus zero or more child threads.
    """

    id: str
    """Unique identifier for this thread."""

    agent: BetaManagedAgentsBedrockSessionThreadAgent
    """Resolved agent definition for this thread.

    Snapshot of the agent at thread creation time.
    """

    archived_at: Optional[datetime] = None
    """When the thread was archived. Null if not archived."""

    created_at: datetime
    """When the thread was created."""

    parent_thread_id: Optional[str] = None
    """Parent thread that spawned this thread. Null for the primary thread."""

    session_id: str
    """The session this thread belongs to."""

    stats: Optional[BetaManagedAgentsSessionThreadStats] = None
    """Timing statistics for this thread. Null until the thread first runs."""

    status: BetaManagedAgentsSessionThreadStatus
    """Current execution status of the thread."""

    type: Literal["session_thread"]

    updated_at: datetime
    """When the thread was last updated."""

    usage: Optional[BetaManagedAgentsSessionThreadUsage] = None
    """Cumulative token usage for this thread. Null until the thread first runs."""
