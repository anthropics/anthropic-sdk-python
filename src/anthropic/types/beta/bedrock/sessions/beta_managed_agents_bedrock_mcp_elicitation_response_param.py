from __future__ import annotations

from typing import Union
from typing_extensions import TypeAlias

from .beta_managed_agents_bedrock_mcp_elicitation_accept_param import BetaManagedAgentsBedrockMCPElicitationAcceptParam
from .beta_managed_agents_bedrock_mcp_elicitation_cancel_param import BetaManagedAgentsBedrockMCPElicitationCancelParam
from .beta_managed_agents_bedrock_mcp_elicitation_decline_param import (
    BetaManagedAgentsBedrockMCPElicitationDeclineParam,
)

__all__ = ["BetaManagedAgentsBedrockMCPElicitationResponseParam"]

BetaManagedAgentsBedrockMCPElicitationResponseParam: TypeAlias = Union[
    BetaManagedAgentsBedrockMCPElicitationAcceptParam,
    BetaManagedAgentsBedrockMCPElicitationDeclineParam,
    BetaManagedAgentsBedrockMCPElicitationCancelParam,
]
"""An answer to an MCP server's request."""
