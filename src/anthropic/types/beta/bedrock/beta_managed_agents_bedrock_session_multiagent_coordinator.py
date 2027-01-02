from typing import List
from typing_extensions import Literal

from ...._models import BaseModel
from .beta_managed_agents_bedrock_session_thread_agent import BetaManagedAgentsBedrockSessionThreadAgent

__all__ = ["BetaManagedAgentsBedrockSessionMultiagentCoordinator"]


class BetaManagedAgentsBedrockSessionMultiagentCoordinator(BaseModel):
    """
    Resolved coordinator topology with full agent definitions for each roster member.
    """

    agents: List[BetaManagedAgentsBedrockSessionThreadAgent]
    """Full `agent` definitions the coordinator may spawn as session threads."""

    type: Literal["coordinator"]
