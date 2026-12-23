from typing import List, Optional
from typing_extensions import Literal

from ...._models import BaseModel
from ..beta_managed_agents_model_config import BetaManagedAgentsModelConfig
from .beta_managed_agents_sandbox_skill import BetaManagedAgentsSandboxSkill
from .beta_managed_agents_bedrock_agent_tool import BetaManagedAgentsBedrockAgentTool
from .beta_managed_agents_aws_agent_core_gateway_mcp_server import BetaManagedAgentsAWSAgentCoreGatewayMCPServer

__all__ = ["BetaManagedAgentsBedrockSessionThreadAgent"]


class BetaManagedAgentsBedrockSessionThreadAgent(BaseModel):
    """Resolved `agent` definition for a single `session_thread` on Amazon Bedrock.

    Snapshot of the agent at thread creation time. The multiagent roster is not repeated here; read it from the session's `agent`.
    """

    id: str
    """Unique identifier of the agent."""

    description: Optional[str] = None
    """Description of what the agent does. Null if unset."""

    mcp_servers: List[BetaManagedAgentsAWSAgentCoreGatewayMCPServer]
    """MCP servers the agent connects to."""

    model: BetaManagedAgentsModelConfig
    """Model the agent uses."""

    name: str
    """Human-readable name of the agent."""

    skills: List[BetaManagedAgentsSandboxSkill]
    """Folders of skills available to the agent, with `{session_id}` filled in."""

    system: Optional[str] = None
    """System prompt. Null if unset."""

    tools: List[BetaManagedAgentsBedrockAgentTool]
    """Tool configurations available to the agent."""

    type: Literal["agent"]

    version: int
    """Version of the agent the snapshot was taken from."""
