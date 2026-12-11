from typing import Union, Optional
from typing_extensions import Literal, Annotated, TypeAlias

from ..._models import BaseModel, UnionDiscriminator
from .beta_managed_agents_auto_policy import BetaManagedAgentsAutoPolicy
from .beta_managed_agents_always_ask_policy import BetaManagedAgentsAlwaysAskPolicy
from .beta_managed_agents_always_allow_policy import BetaManagedAgentsAlwaysAllowPolicy
from .beta_managed_agents_custom_tool_input_schema import BetaManagedAgentsCustomToolInputSchema

__all__ = ["BetaManagedAgentsCustomTool", "PermissionPolicy"]

PermissionPolicy: TypeAlias = Annotated[
    Union[BetaManagedAgentsAlwaysAllowPolicy, BetaManagedAgentsAlwaysAskPolicy, BetaManagedAgentsAutoPolicy],
    UnionDiscriminator("type"),
]
"""Permission policy for this tool.

Can be absent when none was set, which means always_allow.
"""


class BetaManagedAgentsCustomTool(BaseModel):
    """A custom tool as returned in API responses."""

    description: str

    input_schema: BetaManagedAgentsCustomToolInputSchema
    """JSON Schema for custom tool input parameters."""

    name: str

    type: Literal["custom"]

    permission_policy: Optional[PermissionPolicy] = None
    """Permission policy for this tool.

    Can be absent when none was set, which means always_allow.
    """
