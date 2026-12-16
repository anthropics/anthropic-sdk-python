from __future__ import annotations

from typing import Union
from typing_extensions import TypeAlias

from .beta_managed_agents_session_async_tools_enabled_params import BetaManagedAgentsSessionAsyncToolsEnabledParams
from .beta_managed_agents_session_async_tools_disabled_params import BetaManagedAgentsSessionAsyncToolsDisabledParams

__all__ = ["BetaManagedAgentsSessionAsyncToolsParams"]

BetaManagedAgentsSessionAsyncToolsParams: TypeAlias = Union[
    BetaManagedAgentsSessionAsyncToolsEnabledParams, BetaManagedAgentsSessionAsyncToolsDisabledParams
]
"""
Whether the agent can keep working and respond to messages while its tool calls run.
"""
