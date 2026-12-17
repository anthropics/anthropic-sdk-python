from __future__ import annotations

from typing import Dict, List, Union, Iterable, Optional
from typing_extensions import Required, TypeAlias, TypedDict

from ..._types import SequenceNotStr
from ..anthropic_beta_param import AnthropicBetaParam
from .beta_managed_agents_agent_params import BetaManagedAgentsAgentParams
from .beta_managed_agents_budget_limit_param import BetaManagedAgentsBudgetLimitParam
from .beta_managed_agents_file_resource_params import BetaManagedAgentsFileResourceParams
from .beta_managed_agents_session_async_tools_params import BetaManagedAgentsSessionAsyncToolsParams
from .beta_managed_agents_agent_with_overrides_params import BetaManagedAgentsAgentWithOverridesParams
from .beta_managed_agents_memory_store_resource_param import BetaManagedAgentsMemoryStoreResourceParam
from .beta_managed_agents_github_repository_resource_params import BetaManagedAgentsGitHubRepositoryResourceParams
from .sessions.beta_managed_agents_user_message_event_params import BetaManagedAgentsUserMessageEventParams
from .sessions.beta_managed_agents_user_define_outcome_event_params import BetaManagedAgentsUserDefineOutcomeEventParams

__all__ = ["SessionCreateParams", "Agent", "InitialEvent", "Resource"]


class SessionCreateParams(TypedDict, total=False):
    agent: Required[Agent]
    """Agent identifier.

    Accepts the `agent` ID string, which pins the latest version for the session, or
    an `agent` object with both id and version specified.
    """

    environment_id: Required[str]
    """ID of the `environment` defining the container configuration for this session."""

    async_tools: BetaManagedAgentsSessionAsyncToolsParams
    """
    Whether the agent can keep working and respond to messages while its tool calls
    run. Defaults to disabled. Supported on select models; with `enabled`, session
    creation fails with an error if the model does not support async tools.
    """

    budget: BetaManagedAgentsBudgetLimitParam
    """Enforced spend ceiling for the session.

    Omit to create an uncapped session. Every model the session can run — the
    agent's model and each callable agent's model — must have a public list price,
    or the request is rejected with reason `model_not_budgetable`.
    """

    initial_events: Iterable[InitialEvent]
    """Initial events to send to the `session` at creation, processed in order.

    Supports `user.message` and `user.define_outcome` events. Maximum 50 events.
    """

    metadata: Dict[str, str]
    """Arbitrary key-value metadata attached to the session.

    Maximum 16 pairs, keys up to 64 chars, values up to 512 chars.
    """

    resources: Iterable[Resource]
    """Resources (e.g. repositories, files) to mount into the session's container."""

    title: Optional[str]
    """Human-readable session title."""

    vault_ids: SequenceNotStr[str]
    """Vault IDs for stored credentials the agent can use during the session."""

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
    header.
    """

    workspace_id: str
    """Optional header to select the Workspace for this request.

    The value is a Workspace ID (for example, `wrkspc_011CZkZaBF1tNoB5wlCeusgy`).

    Only needed for credentials that can act on more than one Workspace. A
    credential that belongs to a specific Workspace may omit it; if sent, it must
    match that Workspace.
    """


Agent: TypeAlias = Union[str, BetaManagedAgentsAgentParams, BetaManagedAgentsAgentWithOverridesParams]
"""Agent identifier.

Accepts the `agent` ID string, which pins the latest version for the session, or an `agent` object with both id and version specified.
"""

InitialEvent: TypeAlias = Union[BetaManagedAgentsUserMessageEventParams, BetaManagedAgentsUserDefineOutcomeEventParams]
"""An event sent to the `session` immediately after it is created.

Supports `user.message` and `user.define_outcome`.
"""

Resource: TypeAlias = Union[
    BetaManagedAgentsGitHubRepositoryResourceParams,
    BetaManagedAgentsFileResourceParams,
    BetaManagedAgentsMemoryStoreResourceParam,
]
"""Union of resources that can be mounted into a session."""
