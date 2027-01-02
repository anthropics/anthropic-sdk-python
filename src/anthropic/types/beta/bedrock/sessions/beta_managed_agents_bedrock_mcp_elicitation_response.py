from typing import Union
from typing_extensions import Annotated, TypeAlias

from ....._models import UnionDiscriminator
from .beta_managed_agents_bedrock_mcp_elicitation_accept import BetaManagedAgentsBedrockMCPElicitationAccept
from .beta_managed_agents_bedrock_mcp_elicitation_cancel import BetaManagedAgentsBedrockMCPElicitationCancel
from .beta_managed_agents_bedrock_mcp_elicitation_decline import BetaManagedAgentsBedrockMCPElicitationDecline

__all__ = ["BetaManagedAgentsBedrockMCPElicitationResponse"]

BetaManagedAgentsBedrockMCPElicitationResponse: TypeAlias = Annotated[
    Union[
        BetaManagedAgentsBedrockMCPElicitationAccept,
        BetaManagedAgentsBedrockMCPElicitationDecline,
        BetaManagedAgentsBedrockMCPElicitationCancel,
    ],
    UnionDiscriminator("type"),
]
"""An answer to an MCP server's request."""
