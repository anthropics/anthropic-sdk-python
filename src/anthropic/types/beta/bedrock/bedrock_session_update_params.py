from __future__ import annotations

from typing import Dict, List, Optional
from typing_extensions import TypedDict

from ...anthropic_beta_param import AnthropicBetaParam
from ..beta_managed_agents_budget_limit_param import BetaManagedAgentsBudgetLimitParam
from .beta_managed_agents_bedrock_session_agent_update_param import BetaManagedAgentsBedrockSessionAgentUpdateParam

__all__ = ["BedrockSessionUpdateParams"]


class BedrockSessionUpdateParams(TypedDict, total=False):
    agent: Optional[BetaManagedAgentsBedrockSessionAgentUpdateParam]
    """Agent configuration update.

    Only `tools` and `mcp_servers` are updatable mid-session. The session must not
    be running. Null is treated as absent.
    """

    budget: Optional[BetaManagedAgentsBudgetLimitParam]
    """Enforced spend ceiling for the session.

    Set an object to replace the budget of a session that was created with one, or
    `null` to remove it; omit this field to keep the budget. A budget cannot be
    added to a session created without one, and a removed budget cannot be re-added.
    You can change the budget until the session is terminated. An object fails with
    a 400 error if its `max_list_cost` is at or below the session's consumed list
    cost, or if the session has used a model that has no list price. `null` skips
    those two checks, and changes nothing on a session that has no budget. A change
    restarts the work that the budget stopped, with no new event from the client. In
    a session that has an `s3_mount` or `s3_object` resource, restarting the work
    also starts the sandbox if none is running. If the sandbox does not start, the
    update still succeeds. In such a session, `session.error` events report a failed
    mount or copy, or a `working_directory` that cannot be created, and can report
    other causes. If the service does not support this field, the request fails with
    a 400 error that names `budget`, even with `null`, and nothing is saved. A retry
    does not help. To make the other changes, send the request again without this
    field. The session's budget then stays as it was.
    """

    metadata: Optional[Dict[str, Optional[str]]]
    """Changes to the metadata.

    Set a key to a string to add or replace it, or to null to delete it. Omit this
    field to keep the metadata as it is. Do not set the whole field to null. It does
    not clear the metadata: the service either ignores the null or fails the request
    with a 400 error and saves nothing. To clear the metadata, set each key to null.
    """

    title: Optional[str]
    """Human-readable session title. Null leaves the title unchanged."""

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
    header.
    """
