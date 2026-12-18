from __future__ import annotations

from typing import Dict, List, Union, Iterable, Optional
from typing_extensions import TypeAlias, TypedDict

from ..._types import SequenceNotStr
from ..anthropic_beta_param import AnthropicBetaParam
from .beta_managed_agents_agent_params import BetaManagedAgentsAgentParams
from .beta_managed_agents_schedule_params import BetaManagedAgentsScheduleParams
from .beta_managed_agents_budget_limit_param import BetaManagedAgentsBudgetLimitParam
from .beta_managed_agents_file_resource_params import BetaManagedAgentsFileResourceParams
from .beta_managed_agents_session_async_tools_params import BetaManagedAgentsSessionAsyncToolsParams
from .beta_managed_agents_memory_store_resource_param import BetaManagedAgentsMemoryStoreResourceParam
from .beta_managed_agents_deployment_initial_event_params import BetaManagedAgentsDeploymentInitialEventParams
from .beta_managed_agents_github_repository_resource_params import BetaManagedAgentsGitHubRepositoryResourceParams

__all__ = ["DeploymentUpdateParams", "Agent", "Resource"]


class DeploymentUpdateParams(TypedDict, total=False):
    agent: Agent
    """Agent to deploy.

    Accepts the `agent` ID string, which re-pins to the latest version, or an
    `agent` object with both id and version specified. Omit to preserve. Cannot be
    cleared.
    """

    async_tools: BetaManagedAgentsSessionAsyncToolsParams
    """
    Whether the agent in future sessions can keep working and respond to messages
    while its tool calls run. With `enabled`, the request gets a 400 if a model that
    the agent can use does not support async tools. Omit to preserve; cannot be
    null. Applies from the next run.
    """

    budget: Optional[BetaManagedAgentsBudgetLimitParam]
    """Spend ceiling for future sessions.

    Full replacement. Omit to preserve; send null to clear (sessions created
    afterwards are uncapped). The deployment agent's model must have a public list
    price, or the request is rejected; a multiagent roster is re-validated in full
    when each fire copies the cap, which fails closed the same way.
    """

    description: Optional[str]
    """Description. Omit to preserve; send empty string or null to clear."""

    environment_id: str
    """ID of the `environment` where sessions run.

    Omit to preserve. Cannot be cleared.
    """

    initial_events: Iterable[BetaManagedAgentsDeploymentInitialEventParams]
    """Initial events.

    Full replacement. Omit to preserve. Cannot be cleared. At least 1, maximum 50.
    """

    metadata: Optional[Dict[str, Optional[str]]]
    """Metadata patch.

    Set a key to a string to upsert it, or to null to delete it. Omit the field to
    preserve. The stored bag is limited to 16 keys (up to 64 chars each) with values
    up to 512 chars.
    """

    name: str
    """Human-readable name. Must be non-empty. Omit to preserve. Cannot be cleared."""

    resources: Optional[Iterable[Resource]]
    """Session resources.

    Full replacement. Omit to preserve; send empty array or null to clear.
    Maximum 500.
    """

    schedule: Optional[BetaManagedAgentsScheduleParams]
    """Cron schedule.

    Full replacement. Omit to preserve; send null to clear (revert to manual-only).
    """

    vault_ids: Optional[SequenceNotStr[str]]
    """Vault IDs.

    Full replacement. Omit to preserve; send empty array or null to clear.
    Maximum 50.
    """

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


Agent: TypeAlias = Union[str, BetaManagedAgentsAgentParams]
"""Agent to deploy.

Accepts the `agent` ID string, which re-pins to the latest version, or an `agent` object with both id and version specified. Omit to preserve. Cannot be cleared.
"""

Resource: TypeAlias = Union[
    BetaManagedAgentsGitHubRepositoryResourceParams,
    BetaManagedAgentsFileResourceParams,
    BetaManagedAgentsMemoryStoreResourceParam,
]
"""Union of resources that can be mounted into a session."""
