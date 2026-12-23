from __future__ import annotations

from typing import Iterable, Optional
from typing_extensions import Literal, Required, TypedDict

from .beta_managed_agents_memory_tool_config_params import BetaManagedAgentsMemoryToolConfigParams
from ..beta_managed_agents_agent_toolset_default_config_params import BetaManagedAgentsAgentToolsetDefaultConfigParams

__all__ = ["BetaManagedAgentsMemoryToolset20261030Params"]


class BetaManagedAgentsMemoryToolset20261030Params(TypedDict, total=False):
    """
    Gives an agent the memory tools, through which it reads and writes the memory stores attached to its session. An entry with `type` alone enables every memory tool with `always_allow`.

    A thread is offered a memory tool only if its own agent's entry enables it and the session has a `memory_store` resource. A writing tool also needs a store attached `read_write`.
    """

    type: Required[Literal["memory_toolset_20261030"]]

    configs: Optional[Iterable[BetaManagedAgentsMemoryToolConfigParams]]
    """Per-tool configuration overrides. Null is treated as an empty array."""

    default_config: Optional[BetaManagedAgentsAgentToolsetDefaultConfigParams]
    """Default configuration applied to all tools in this set.

    Defaults: `enabled` true, `permission_policy` `always_allow`.
    """
