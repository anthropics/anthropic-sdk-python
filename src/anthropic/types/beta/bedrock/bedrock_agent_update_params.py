from __future__ import annotations

from typing import Dict, List, Union, Iterable, Optional
from typing_extensions import TypeAlias, TypedDict

from ...anthropic_beta_param import AnthropicBetaParam
from .beta_managed_agents_sandbox_skill_params import BetaManagedAgentsSandboxSkillParams
from .beta_managed_agents_bedrock_agent_tool_params import BetaManagedAgentsBedrockAgentToolParams
from .beta_managed_agents_bedrock_model_config_params import BetaManagedAgentsBedrockModelConfigParams
from .beta_managed_agents_bedrock_multiagent_coordinator_params import (
    BetaManagedAgentsBedrockMultiagentCoordinatorParams,
)
from .beta_managed_agents_aws_agent_core_gateway_mcp_server_params import (
    BetaManagedAgentsAWSAgentCoreGatewayMCPServerParams,
)

__all__ = ["BedrockAgentUpdateParams", "Model"]


class BedrockAgentUpdateParams(TypedDict, total=False):
    description: Optional[str]
    """Description. Omit to preserve; send null to clear."""

    mcp_servers: Optional[Iterable[BetaManagedAgentsAWSAgentCoreGatewayMCPServerParams]]
    """MCP servers.

    Full replacement. Omit to preserve; send empty array or `null` to clear. Names
    must be unique. Maximum 20. Every server must be referenced by an `mcp_toolset`
    in the agent's resulting `tools`; unreferenced servers are rejected.
    """

    metadata: Optional[Dict[str, Optional[str]]]
    """Changes to the metadata.

    Set a key to a string to add or replace it, or to null to delete it. Omit this
    field to keep the metadata as it is. Do not set the whole field to null. It does
    not clear the metadata: the service either ignores the null or fails the request
    with a 400 error and saves nothing. To clear the metadata, set each key to null.
    The stored metadata is limited to 16 keys (up to 64 characters each) with values
    up to 512 characters.
    """

    model: Model
    """Model identifier.

    Amazon Bedrock takes an inference profile ID, such as
    `us.anthropic.claude-sonnet-5-5`. The prefix of the ID, such as `us.`, `eu.` or
    `global.`, decides where the model runs. Amazon Bedrock refuses these with a 400
    error: a Claude model name (`claude-sonnet-5-5`), an ID with no geography prefix
    (`anthropic.claude-sonnet-5-5`) and an inference profile ARN. Send the inference
    profile ID as a string, or as `id` in an object. Full replacement. Omit to
    preserve. Cannot be cleared.
    """

    multiagent: Optional[BetaManagedAgentsBedrockMultiagentCoordinatorParams]
    """Multiagent orchestration configuration.

    Amazon Bedrock supports only the `coordinator` type: a request with any other
    type fails with a 400 error. Full replacement. Omit to preserve; send null to
    clear.
    """

    name: str
    """Human-readable name. Must be non-empty. Omit to preserve. Cannot be cleared."""

    skills: Optional[Iterable[BetaManagedAgentsSandboxSkillParams]]
    """Folders of skills.

    Full replacement. Omit to preserve; send empty array or null to clear.
    Maximum 20.
    """

    system: Optional[str]
    """System prompt. Omit to preserve; send null to clear."""

    tools: Optional[Iterable[BetaManagedAgentsBedrockAgentToolParams]]
    """Tool configurations available to the agent.

    Full replacement. Omit to preserve; send empty array or null to clear.
    Maximum 128. `web_fetch` and `web_search` are not supported on Amazon Bedrock: a
    `configs` entry that names either fails with a 400 error.
    """

    version: Optional[int]
    """The agent's current version, used to prevent concurrent overwrites.

    Obtain this value from a create or retrieve response. Must be at least 1 if
    specified. When supplied, the request fails if it does not match the server's
    current version; omit, or send null, to apply the update unconditionally.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
    header.
    """


Model: TypeAlias = Union[str, BetaManagedAgentsBedrockModelConfigParams]
"""Model identifier.

Amazon Bedrock takes an inference profile ID, such as `us.anthropic.claude-sonnet-5-5`. The prefix of the ID, such as `us.`, `eu.` or `global.`, decides where the model runs. Amazon Bedrock refuses these with a 400 error: a Claude model name (`claude-sonnet-5-5`), an ID with no geography prefix (`anthropic.claude-sonnet-5-5`) and an inference profile ARN. Send the inference profile ID as a string, or as `id` in an object. Full replacement. Omit to preserve. Cannot be cleared.
"""
