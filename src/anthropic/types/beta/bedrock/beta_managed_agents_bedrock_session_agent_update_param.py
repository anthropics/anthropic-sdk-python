from __future__ import annotations

from typing import Iterable, Optional
from typing_extensions import TypedDict

from .beta_managed_agents_bedrock_agent_tool_params import BetaManagedAgentsBedrockAgentToolParams
from .beta_managed_agents_aws_agent_core_gateway_mcp_server_params import (
    BetaManagedAgentsAWSAgentCoreGatewayMCPServerParams,
)

__all__ = ["BetaManagedAgentsBedrockSessionAgentUpdateParam"]


class BetaManagedAgentsBedrockSessionAgentUpdateParam(TypedDict, total=False):
    """Mid-session agent configuration update.

    Only `tools` and `mcp_servers` are updatable. Full replacement: the provided array becomes the new value. To preserve existing entries, GET the session, modify the array, and POST it back.
    """

    mcp_servers: Optional[Iterable[BetaManagedAgentsAWSAgentCoreGatewayMCPServerParams]]
    """Replacement MCP server list.

    Full replacement: the provided array becomes the new value. Send an empty array
    or null to clear; omit to preserve.
    """

    tools: Optional[Iterable[BetaManagedAgentsBedrockAgentToolParams]]
    """Replacement tool list.

    Full replacement: the provided array becomes the new value. Send an empty array
    or null to clear; omit to preserve. `web_fetch` and `web_search` are not
    supported on Amazon Bedrock: a `configs` entry that names either fails with a
    400 error.
    """
