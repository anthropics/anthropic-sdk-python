from typing import Union
from typing_extensions import Annotated, TypeAlias

from ..._models import UnionDiscriminator
from .beta_managed_agents_session_async_tools_enabled import BetaManagedAgentsSessionAsyncToolsEnabled
from .beta_managed_agents_session_async_tools_disabled import BetaManagedAgentsSessionAsyncToolsDisabled

__all__ = ["BetaManagedAgentsSessionAsyncTools"]

BetaManagedAgentsSessionAsyncTools: TypeAlias = Annotated[
    Union[BetaManagedAgentsSessionAsyncToolsEnabled, BetaManagedAgentsSessionAsyncToolsDisabled],
    UnionDiscriminator("type"),
]
"""
Whether the agent can keep working and respond to messages while its tool calls run. Open union: clients must tolerate unknown variants.
"""
