from typing import Union
from typing_extensions import Annotated, TypeAlias

from ...._models import BaseModel, UnionDiscriminator
from ..beta_managed_agents_auto_policy import BetaManagedAgentsAutoPolicy
from .beta_managed_agents_memory_tool_name import BetaManagedAgentsMemoryToolName
from ..beta_managed_agents_always_ask_policy import BetaManagedAgentsAlwaysAskPolicy
from ..beta_managed_agents_always_allow_policy import BetaManagedAgentsAlwaysAllowPolicy

__all__ = ["BetaManagedAgentsMemoryToolConfig", "PermissionPolicy"]

PermissionPolicy: TypeAlias = Annotated[
    Union[BetaManagedAgentsAlwaysAllowPolicy, BetaManagedAgentsAlwaysAskPolicy, BetaManagedAgentsAutoPolicy],
    UnionDiscriminator("type"),
]
"""Permission policy for tool execution."""


class BetaManagedAgentsMemoryToolConfig(BaseModel):
    """Configuration for a specific memory tool, with every default filled in."""

    enabled: bool

    name: BetaManagedAgentsMemoryToolName
    """Memory tool identifier.

    `memory_list`, `memory_read` and `memory_search` read. `memory_write`,
    `memory_str_replace`, `memory_append` and `memory_delete` write.
    """

    permission_policy: PermissionPolicy
    """Permission policy for tool execution."""

    type: BetaManagedAgentsMemoryToolName
    """The same value as `name`."""
