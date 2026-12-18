from __future__ import annotations

from typing import Union
from typing_extensions import TypeAlias

from ..beta_managed_agents_custom_tool_params import BetaManagedAgentsCustomToolParams
from ..beta_managed_agents_mcp_toolset_params import BetaManagedAgentsMCPToolsetParams
from ..beta_managed_agents_agent_toolset20260401_params import BetaManagedAgentsAgentToolset20260401Params
from .beta_managed_agents_memory_toolset20261030_params import BetaManagedAgentsMemoryToolset20261030Params

__all__ = ["BetaManagedAgentsBedrockAgentToolParams"]

BetaManagedAgentsBedrockAgentToolParams: TypeAlias = Union[
    BetaManagedAgentsAgentToolset20260401Params,
    BetaManagedAgentsMCPToolsetParams,
    BetaManagedAgentsCustomToolParams,
    BetaManagedAgentsMemoryToolset20261030Params,
]
"""
Union type for tool configurations in the tools array of an agent on Amazon Bedrock.

Amazon Bedrock does not support the `web_fetch` and `web_search` tools, so `agent_toolset_20260401` holds only `bash`, `read`, `write`, `edit`, `glob` and `grep`. A request fails with a 400 error if a `configs` entry of an `agent_toolset_20260401` tool names `web_fetch` or `web_search`, even with `enabled: false`.
"""
