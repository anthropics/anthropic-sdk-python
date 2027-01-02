from __future__ import annotations

from typing import Union
from typing_extensions import TypeAlias

from ..beta_managed_agents_agent_params import BetaManagedAgentsAgentParams
from ..beta_managed_agents_multiagent_self_params import BetaManagedAgentsMultiagentSelfParams

__all__ = ["BetaManagedAgentsBedrockMultiagentRosterEntryParams"]

BetaManagedAgentsBedrockMultiagentRosterEntryParams: TypeAlias = Union[
    str, BetaManagedAgentsAgentParams, BetaManagedAgentsMultiagentSelfParams
]
"""
An entry in a multiagent roster: an agent ID string, a versioned agent reference, or `self`.
"""
