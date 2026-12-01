from typing import Union
from typing_extensions import Annotated, TypeAlias

from ...._models import UnionDiscriminator
from ..beta_managed_agents_custom_tool import BetaManagedAgentsCustomTool
from ..beta_managed_agents_mcp_toolset import BetaManagedAgentsMCPToolset
from ..beta_managed_agents_agent_toolset20260401 import BetaManagedAgentsAgentToolset20260401
from .beta_managed_agents_memory_toolset20261030 import BetaManagedAgentsMemoryToolset20261030

__all__ = ["BetaManagedAgentsBedrockAgentTool"]

BetaManagedAgentsBedrockAgentTool: TypeAlias = Annotated[
    Union[
        BetaManagedAgentsAgentToolset20260401,
        BetaManagedAgentsMCPToolset,
        BetaManagedAgentsCustomTool,
        BetaManagedAgentsMemoryToolset20261030,
    ],
    UnionDiscriminator("type"),
]
"""Union type for tool configurations returned in API responses on Amazon Bedrock."""
