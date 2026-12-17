from typing import Dict, List, Optional
from datetime import datetime
from typing_extensions import Literal

from ...._models import BaseModel
from ..beta_managed_agents_budget_limit import BetaManagedAgentsBudgetLimit
from ..beta_managed_agents_session_stats import BetaManagedAgentsSessionStats
from ..beta_managed_agents_session_usage import BetaManagedAgentsSessionUsage
from .beta_managed_agents_caller_identity import BetaManagedAgentsCallerIdentity
from .beta_managed_agents_bedrock_session_agent import BetaManagedAgentsBedrockSessionAgent
from .beta_managed_agents_bedrock_session_resource import BetaManagedAgentsBedrockSessionResource
from ..beta_managed_agents_aws_role_execution_identity import BetaManagedAgentsAWSRoleExecutionIdentity
from ..beta_managed_agents_outcome_evaluation_resource import BetaManagedAgentsOutcomeEvaluationResource

__all__ = ["BetaManagedAgentsBedrockSession"]


class BetaManagedAgentsBedrockSession(BaseModel):
    """A Managed Agents `session` on Amazon Bedrock."""

    id: str
    """Unique identifier of the session."""

    agent: BetaManagedAgentsBedrockSessionAgent
    """The session's copy of its agent."""

    archived_at: Optional[datetime] = None
    """When the session was archived. Null if not archived."""

    budget: Optional[BetaManagedAgentsBudgetLimit] = None
    """The session's enforced spend ceiling, or null when no budget is set.

    The field can also be absent: read that as no budget.
    """

    created_at: datetime
    """When the session was created."""

    created_by: Optional[BetaManagedAgentsCallerIdentity] = None
    """The caller that created the session. Null when no creator was recorded."""

    environment_id: str
    """ARN of the sandbox where the session's built-in tools run."""

    metadata: Dict[str, str]
    """Arbitrary key-value metadata."""

    outcome_evaluations: List[BetaManagedAgentsOutcomeEvaluationResource]
    """Per-outcome evaluation state.

    Amazon Bedrock does not support outcomes, so the list is empty unless the
    session already holds one.
    """

    resource_arn: Optional[str] = None
    """ARN of the session itself, not of an IAM role.

    It never changes. Null for a session that was created without one.
    """

    resources: List[BetaManagedAgentsBedrockSessionResource]
    """Resources of the session's sandbox.

    They cannot be changed after the session is created.
    """

    stats: BetaManagedAgentsSessionStats
    """Timing statistics for the session."""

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

    usage: BetaManagedAgentsSessionUsage
    """Cumulative token usage for the session."""

    working_directory: str
    """Absolute path in the sandbox where the session's built-in tools start."""

    execution_identity: Optional[BetaManagedAgentsAWSRoleExecutionIdentity] = None
    """
    The IAM role that the session runs as, as an object:
    `{"type": "aws_role", "role_arn": "<role ARN>"}`. The role is set when the
    session is created and does not change. It is not the execution role of the
    sandbox that `environment_id` names. This field is null only for a session that
    was stored with no role, which no request can create.
    """
