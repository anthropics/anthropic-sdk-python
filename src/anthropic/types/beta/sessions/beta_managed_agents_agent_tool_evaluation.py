from typing import Union
from typing_extensions import Annotated, TypeAlias

from ...._models import UnionDiscriminator
from .beta_managed_agents_agent_tool_evaluation_auto import BetaManagedAgentsAgentToolEvaluationAuto
from .beta_managed_agents_agent_tool_evaluation_ask_once import BetaManagedAgentsAgentToolEvaluationAskOnce
from .beta_managed_agents_agent_tool_evaluation_always_ask import BetaManagedAgentsAgentToolEvaluationAlwaysAsk
from .beta_managed_agents_agent_tool_evaluation_always_allow import BetaManagedAgentsAgentToolEvaluationAlwaysAllow
from .beta_managed_agents_agent_tool_evaluation_previously_confirmed import (
    BetaManagedAgentsAgentToolEvaluationPreviouslyConfirmed,
)

__all__ = ["BetaManagedAgentsAgentToolEvaluation"]

BetaManagedAgentsAgentToolEvaluation: TypeAlias = Annotated[
    Union[
        BetaManagedAgentsAgentToolEvaluationAlwaysAllow,
        BetaManagedAgentsAgentToolEvaluationAlwaysAsk,
        BetaManagedAgentsAgentToolEvaluationAuto,
        BetaManagedAgentsAgentToolEvaluationPreviouslyConfirmed,
        BetaManagedAgentsAgentToolEvaluationAskOnce,
    ],
    UnionDiscriminator("type"),
]
"""
Names the resolved permission_policy that produced evaluated_permission, and under auto carries the judgement. Open union: clients must tolerate unknown variants.
"""
