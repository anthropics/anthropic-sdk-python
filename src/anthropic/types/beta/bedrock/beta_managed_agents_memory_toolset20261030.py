from typing import List
from typing_extensions import Literal

from ...._models import BaseModel
from .beta_managed_agents_memory_tool_config import BetaManagedAgentsMemoryToolConfig
from ..beta_managed_agents_agent_toolset_default_config import BetaManagedAgentsAgentToolsetDefaultConfig

__all__ = ["BetaManagedAgentsMemoryToolset20261030"]


class BetaManagedAgentsMemoryToolset20261030(BaseModel):
    """The memory toolset of an agent, with every default filled in."""

    configs: List[BetaManagedAgentsMemoryToolConfig]
    """The entries the request sent, in its order. Empty if it sent none."""

    default_config: BetaManagedAgentsAgentToolsetDefaultConfig
    """Resolved default configuration for agent tools."""

    type: Literal["memory_toolset_20261030"]
