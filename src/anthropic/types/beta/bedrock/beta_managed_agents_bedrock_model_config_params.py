from __future__ import annotations

from typing import Union, Optional
from typing_extensions import Literal, Required, TypeAlias, TypedDict

from ..beta_managed_agents_effort_low_param import BetaManagedAgentsEffortLowParam
from ..beta_managed_agents_effort_max_param import BetaManagedAgentsEffortMaxParam
from ..beta_managed_agents_effort_high_param import BetaManagedAgentsEffortHighParam
from ..beta_managed_agents_effort_xhigh_param import BetaManagedAgentsEffortXhighParam
from ..beta_managed_agents_effort_medium_param import BetaManagedAgentsEffortMediumParam

__all__ = ["BetaManagedAgentsBedrockModelConfigParams", "Effort"]

Effort: TypeAlias = Union[
    Literal["low", "medium", "high", "xhigh", "max"],
    BetaManagedAgentsEffortLowParam,
    BetaManagedAgentsEffortMediumParam,
    BetaManagedAgentsEffortHighParam,
    BetaManagedAgentsEffortXhighParam,
    BetaManagedAgentsEffortMaxParam,
]
"""How hard Claude works on each inference call.

Accepts a bare level string (`"high"`) or `{"type": "high"}`. When omitted, the model's default level applies, if the model has one. An agent update that omits it and sends the stored model ID keeps the stored level, if the model still accepts that level.
"""


class BetaManagedAgentsBedrockModelConfigParams(TypedDict, total=False):
    """An object that defines additional configuration control over model use"""

    id: Required[str]
    """
    The inference profile ID of the model, such as `us.anthropic.claude-sonnet-5-5`.
    """

    effort: Optional[Effort]
    """How hard Claude works on each inference call.

    Accepts a bare level string (`"high"`) or `{"type": "high"}`. When omitted, the
    model's default level applies, if the model has one. An agent update that omits
    it and sends the stored model ID keeps the stored level, if the model still
    accepts that level.
    """
