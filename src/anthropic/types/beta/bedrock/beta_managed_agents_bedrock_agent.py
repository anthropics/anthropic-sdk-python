from typing import Dict, List, Optional
from datetime import datetime
from typing_extensions import Literal

from ...._models import BaseModel
from ..beta_managed_agents_model_config import BetaManagedAgentsModelConfig
from .beta_managed_agents_sandbox_skill import BetaManagedAgentsSandboxSkill
from .beta_managed_agents_caller_identity import BetaManagedAgentsCallerIdentity
from .beta_managed_agents_bedrock_agent_tool import BetaManagedAgentsBedrockAgentTool
from ..beta_managed_agents_aws_role_execution_identity import BetaManagedAgentsAWSRoleExecutionIdentity
from .beta_managed_agents_bedrock_multiagent_coordinator import BetaManagedAgentsBedrockMultiagentCoordinator
from .beta_managed_agents_aws_agent_core_gateway_mcp_server import BetaManagedAgentsAWSAgentCoreGatewayMCPServer

__all__ = ["BetaManagedAgentsBedrockAgent"]


class BetaManagedAgentsBedrockAgent(BaseModel):
    """A Managed Agents `agent` on Amazon Bedrock."""

    id: str
    """Unique identifier of the agent."""

    archived_at: Optional[datetime] = None
    """When the agent was archived. Null if not archived."""

    created_at: datetime
    """When version 1 was created. The same on every version."""

    created_by: Optional[BetaManagedAgentsCallerIdentity] = None
    """The caller that created the agent.

    The same on every version. Null when no creator was recorded.
    """

    description: Optional[str] = None
    """Description of what the agent does. Null until set."""

    mcp_servers: List[BetaManagedAgentsAWSAgentCoreGatewayMCPServer]
    """MCP servers the agent connects to."""

    metadata: Dict[str, str]
    """Arbitrary key-value metadata."""

    model: BetaManagedAgentsModelConfig
    """Model the agent uses."""

    multiagent: Optional[BetaManagedAgentsBedrockMultiagentCoordinator] = None
    """Multiagent orchestration configuration. Null when the agent is single-threaded."""

    name: str
    """Human-readable name of the agent."""

    resource_arn: Optional[str] = None
    """ARN of the agent itself, not of an IAM role.

    It never changes. Null for an agent that was created without one.
    """

    skills: List[BetaManagedAgentsSandboxSkill]
    """Folders of skills available to the agent."""

    system: Optional[str] = None
    """System prompt. Null until set."""

    tools: List[BetaManagedAgentsBedrockAgentTool]
    """Tool configurations available to the agent, with every default filled in."""

    type: Literal["agent"]

    updated_at: datetime
    """When this version was written."""

    version: int
    """The agent's current version.

    Starts at 1 and increments when an update changes the agent.
    """

    execution_identity: Optional[BetaManagedAgentsAWSRoleExecutionIdentity] = None
    """
    The IAM role that a session of this agent can take when its create-session
    request names no role (see the text of `execution_identity` on create session),
    as an object: `{"type": "aws_role", "role_arn": "<role ARN>"}`. It is set when
    the agent is created and never changes, so every version returns the same value.
    A different role needs a new agent. This field does not limit the roles of the
    agent's sessions: a create-session request can name another role. It is not the
    execution role of the session's sandbox. This field is null only for an agent
    that was stored with no role, which no request can create.
    """
