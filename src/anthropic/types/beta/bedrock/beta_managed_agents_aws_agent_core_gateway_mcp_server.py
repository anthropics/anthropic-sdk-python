from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsAWSAgentCoreGatewayMCPServer"]


class BetaManagedAgentsAWSAgentCoreGatewayMCPServer(BaseModel):
    """
    MCP server connection through an Amazon Bedrock AgentCore gateway as returned in API responses.
    """

    gateway_arn: str
    """ARN of the gateway."""

    name: str
    """Unique name of this server, referenced by mcp_toolset configurations."""

    type: Literal["aws_agentcore_gateway"]
