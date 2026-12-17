from __future__ import annotations

from typing import Union
from typing_extensions import TypeAlias

from .beta_managed_agents_auto_policy_param import BetaManagedAgentsAutoPolicyParam
from .beta_managed_agents_ask_once_policy_param import BetaManagedAgentsAskOncePolicyParam
from .beta_managed_agents_always_allow_policy_param import BetaManagedAgentsAlwaysAllowPolicyParam

__all__ = ["BetaManagedAgentsMCPSkillPermissionPolicyParam"]

BetaManagedAgentsMCPSkillPermissionPolicyParam: TypeAlias = Union[
    BetaManagedAgentsAlwaysAllowPolicyParam, BetaManagedAgentsAskOncePolicyParam, BetaManagedAgentsAutoPolicyParam
]
"""Permission policy for reading a skill from an MCP server."""
