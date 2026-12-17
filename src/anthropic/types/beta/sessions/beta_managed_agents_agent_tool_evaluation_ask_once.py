from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsAgentToolEvaluationAskOnce"]


class BetaManagedAgentsAgentToolEvaluationAskOnce(BaseModel):
    """This version of the MCP skill has no current approval in this session.

    The skill's permission_policy is ask_once, so evaluated_permission is "ask".
    """

    type: Literal["ask_once"]
