from __future__ import annotations

from typing import Dict, Union, Optional
from typing_extensions import Literal, Required, TypeAlias, TypedDict

from .beta_managed_agents_auto_policy_param import BetaManagedAgentsAutoPolicyParam
from .beta_managed_agents_always_ask_policy_param import BetaManagedAgentsAlwaysAskPolicyParam
from .beta_managed_agents_always_allow_policy_param import BetaManagedAgentsAlwaysAllowPolicyParam
from .beta_managed_agents_custom_tool_input_schema_param import BetaManagedAgentsCustomToolInputSchemaParam

__all__ = ["BetaManagedAgentsCustomToolParams", "InputSchema", "PermissionPolicy"]

InputSchema: TypeAlias = Union[BetaManagedAgentsCustomToolInputSchemaParam, Dict[str, object]]
"""JSON Schema defining the expected input parameters for the tool."""

PermissionPolicy: TypeAlias = Union[
    BetaManagedAgentsAlwaysAllowPolicyParam, BetaManagedAgentsAlwaysAskPolicyParam, BetaManagedAgentsAutoPolicyParam
]
"""Permission policy for this tool, evaluated by the server for each call.

The decision is in `evaluated_permission` on the call's `agent.custom_tool_use` event. On allow the client runs the tool and sends `user.custom_tool_result`. On ask the client first answers with `user.tool_confirmation` naming the event id and, if it allowed the call, runs the tool and sends `user.custom_tool_result` for the same id. On deny the client does not run the tool: the server closes the call with an error result itself, any result the client sends for that id has no effect, and the agent continues. Defaults to always_allow.
"""


class BetaManagedAgentsCustomToolParams(TypedDict, total=False):
    """A custom tool that the API client runs rather than the agent.

    Calls reach the client as `agent.custom_tool_use` events, and each event says what the client does next. The tool's `permission_policy` sets how the server decides each call: it allows the call (`always_allow`), asks for a `user.tool_confirmation` first (`always_ask`), or judges each call and can allow it, ask or refuse it (`auto`).
    """

    description: Required[str]
    """
    Description of what the tool does, shown to the agent to help it decide when to
    use the tool.
    """

    input_schema: Required[InputSchema]
    """JSON Schema defining the expected input parameters for the tool."""

    name: Required[str]
    """Unique name for the tool.

    1-128 characters; letters, digits, underscores, and hyphens.
    """

    type: Required[Literal["custom"]]

    permission_policy: Optional[PermissionPolicy]
    """Permission policy for this tool, evaluated by the server for each call.

    The decision is in `evaluated_permission` on the call's `agent.custom_tool_use`
    event. On allow the client runs the tool and sends `user.custom_tool_result`. On
    ask the client first answers with `user.tool_confirmation` naming the event id
    and, if it allowed the call, runs the tool and sends `user.custom_tool_result`
    for the same id. On deny the client does not run the tool: the server closes the
    call with an error result itself, any result the client sends for that id has no
    effect, and the agent continues. Defaults to always_allow.
    """
