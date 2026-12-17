from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaManagedAgentsAWSAgentCoreGatewayMCPServerParams"]


class BetaManagedAgentsAWSAgentCoreGatewayMCPServerParams(TypedDict, total=False):
    """MCP server connection through an Amazon Bedrock AgentCore gateway."""

    gateway_arn: Required[str]
    """ARN of the gateway. Each server of an agent names a different gateway."""

    name: Required[str]
    """Unique name for this server, referenced by mcp_toolset configurations.

    1-255 characters.
    """

    type: Required[Literal["aws_agentcore_gateway"]]
