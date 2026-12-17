from typing import Union
from typing_extensions import Annotated, TypeAlias

from ..._models import UnionDiscriminator
from .beta_managed_agents_auto_policy import BetaManagedAgentsAutoPolicy
from .beta_managed_agents_ask_once_policy import BetaManagedAgentsAskOncePolicy
from .beta_managed_agents_always_allow_policy import BetaManagedAgentsAlwaysAllowPolicy

__all__ = ["BetaManagedAgentsMCPSkillPermissionPolicy"]

BetaManagedAgentsMCPSkillPermissionPolicy: TypeAlias = Annotated[
    Union[BetaManagedAgentsAlwaysAllowPolicy, BetaManagedAgentsAskOncePolicy, BetaManagedAgentsAutoPolicy],
    UnionDiscriminator("type"),
]
"""Permission policy for reading a skill from an MCP server."""
