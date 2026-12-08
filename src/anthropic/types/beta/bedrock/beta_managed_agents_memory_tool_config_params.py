from __future__ import annotations

from typing import Union, Optional
from typing_extensions import Required, TypeAlias, TypedDict

from .beta_managed_agents_memory_tool_name import BetaManagedAgentsMemoryToolName
from ..beta_managed_agents_auto_policy_param import BetaManagedAgentsAutoPolicyParam
from ..beta_managed_agents_always_ask_policy_param import BetaManagedAgentsAlwaysAskPolicyParam
from ..beta_managed_agents_always_allow_policy_param import BetaManagedAgentsAlwaysAllowPolicyParam

__all__ = ["BetaManagedAgentsMemoryToolConfigParams", "PermissionPolicy"]

PermissionPolicy: TypeAlias = Union[
    BetaManagedAgentsAlwaysAllowPolicyParam, BetaManagedAgentsAlwaysAskPolicyParam, BetaManagedAgentsAutoPolicyParam
]
"""Permission policy for this tool. Overrides the default_config setting."""


class BetaManagedAgentsMemoryToolConfigParams(TypedDict, total=False):
    """Configuration override for a specific memory tool."""

    name: Required[BetaManagedAgentsMemoryToolName]
    """The memory tool this entry configures. At most one entry per tool."""

    enabled: Optional[bool]
    """Whether this tool is enabled and available to Claude.

    Overrides the default_config setting.
    """

    permission_policy: Optional[PermissionPolicy]
    """Permission policy for this tool. Overrides the default_config setting."""

    type: BetaManagedAgentsMemoryToolName
    """Optional. Must equal `name`."""
