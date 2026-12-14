from __future__ import annotations

from typing import Union, Iterable, Optional
from typing_extensions import Literal, Required, TypeAlias, TypedDict

from .beta_managed_agents_sandbox_skill_params import BetaManagedAgentsSandboxSkillParams
from .beta_managed_agents_bedrock_agent_tool_params import BetaManagedAgentsBedrockAgentToolParams
from .beta_managed_agents_bedrock_model_config_params import BetaManagedAgentsBedrockModelConfigParams
from .beta_managed_agents_aws_agent_core_gateway_mcp_server_params import (
    BetaManagedAgentsAWSAgentCoreGatewayMCPServerParams,
)

__all__ = ["BetaManagedAgentsBedrockAgentWithOverridesParams", "Model"]

Model: TypeAlias = Union[str, BetaManagedAgentsBedrockModelConfigParams]
"""Replacement model.

Amazon Bedrock takes an inference profile ID, such as `us.anthropic.claude-sonnet-5-5`. The prefix of the ID, such as `us.`, `eu.` or `global.`, decides where the model runs. Amazon Bedrock refuses these with a 400 error: a Claude model name (`claude-sonnet-5-5`), an ID with no geography prefix (`anthropic.claude-sonnet-5-5`) and an inference profile ARN. Send the inference profile ID as a string, or as `id` in an object. Omit to use the agent's model.
"""


class BetaManagedAgentsBedrockAgentWithOverridesParams(TypedDict, total=False):
    """Reference to an `agent` plus optional configuration overrides.

    Each provided field replaces the agent's value for this session; the agent resource is unchanged.
    """

    id: Required[str]
    """The `agent` ID."""

    type: Required[Literal["agent_with_overrides"]]

    mcp_servers: Optional[Iterable[BetaManagedAgentsAWSAgentCoreGatewayMCPServerParams]]
    """Replacement MCP server list.

    Full replacement: the provided array becomes the MCP servers. Send an empty
    array or null to clear; omit to preserve the agent's servers. Maximum 20.
    """

    model: Model
    """Replacement model.

    Amazon Bedrock takes an inference profile ID, such as
    `us.anthropic.claude-sonnet-5-5`. The prefix of the ID, such as `us.`, `eu.` or
    `global.`, decides where the model runs. Amazon Bedrock refuses these with a 400
    error: a Claude model name (`claude-sonnet-5-5`), an ID with no geography prefix
    (`anthropic.claude-sonnet-5-5`) and an inference profile ARN. Send the inference
    profile ID as a string, or as `id` in an object. Omit to use the agent's model.
    """

    skills: Optional[Iterable[BetaManagedAgentsSandboxSkillParams]]
    """Replacement list of skills folders.

    Full replacement: the provided array becomes the skills. Send an empty array or
    null to clear; omit to preserve the agent's skills. Maximum 20.
    """

    system: Optional[str]
    """Replacement system prompt.

    Up to 100,000 characters. Set to null to clear the agent's system prompt; omit
    to preserve it.
    """

    tools: Optional[Iterable[BetaManagedAgentsBedrockAgentToolParams]]
    """Replacement tool list.

    Full replacement: the provided array becomes the tool configuration. Send an
    empty array or null to clear; omit to preserve the agent's tools. Maximum 128.
    `web_fetch` and `web_search` are not supported on Amazon Bedrock: a `configs`
    entry that names either fails with a 400 error.
    """

    version: Optional[int]
    """The specific `agent` version to use.

    Omit, or send null, to use the latest version.
    """
