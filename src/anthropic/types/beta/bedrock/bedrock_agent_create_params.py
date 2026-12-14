from __future__ import annotations

from typing import Dict, List, Union, Iterable, Optional
from typing_extensions import Required, TypeAlias, TypedDict

from ...anthropic_beta_param import AnthropicBetaParam
from .beta_managed_agents_sandbox_skill_params import BetaManagedAgentsSandboxSkillParams
from .beta_managed_agents_bedrock_agent_tool_params import BetaManagedAgentsBedrockAgentToolParams
from .beta_managed_agents_bedrock_model_config_params import BetaManagedAgentsBedrockModelConfigParams
from ..beta_managed_agents_aws_role_execution_identity_params import BetaManagedAgentsAWSRoleExecutionIdentityParams
from .beta_managed_agents_bedrock_multiagent_coordinator_params import (
    BetaManagedAgentsBedrockMultiagentCoordinatorParams,
)
from .beta_managed_agents_aws_agent_core_gateway_mcp_server_params import (
    BetaManagedAgentsAWSAgentCoreGatewayMCPServerParams,
)

__all__ = ["BedrockAgentCreateParams", "Model"]


class BedrockAgentCreateParams(TypedDict, total=False):
    execution_identity: Required[BetaManagedAgentsAWSRoleExecutionIdentityParams]
    """
    The IAM role, in your account, that a session of this agent can take when its
    create-session request names no role (see the text of `execution_identity` on
    create session), as an object: `{"type": "aws_role", "role_arn": "<role ARN>"}`.
    This field is required: if a create-agent request names no role, or an empty
    one, Amazon Bedrock refuses it with a 400 error. The role cannot be set, changed
    or removed after the agent is created: a different role needs a new agent. This
    field does not limit the roles of the agent's sessions: a create-session request
    can name another role. It is not the execution role of the session's sandbox.
    Only a caller that signs in as an IAM role can send a role, so only such a
    caller can create an agent.
    """

    model: Required[Model]
    """Model identifier.

    Amazon Bedrock takes an inference profile ID, such as
    `us.anthropic.claude-sonnet-5-5`. The prefix of the ID, such as `us.`, `eu.` or
    `global.`, decides where the model runs. Amazon Bedrock refuses these with a 400
    error: a Claude model name (`claude-sonnet-5-5`), an ID with no geography prefix
    (`anthropic.claude-sonnet-5-5`) and an inference profile ARN. Send the inference
    profile ID as a string, or as `id` in an object.
    """

    name: Required[str]
    """Human-readable name for the agent."""

    description: Optional[str]
    """Description of what the agent does."""

    mcp_servers: Optional[Iterable[BetaManagedAgentsAWSAgentCoreGatewayMCPServerParams]]
    """MCP servers this agent connects to.

    Maximum 20. Names must be unique within the array. Every server must be
    referenced by an `mcp_toolset` in `tools`; unreferenced servers are rejected.
    Null is treated as an empty array.
    """

    metadata: Dict[str, str]
    """Arbitrary key-value metadata.

    Maximum 16 pairs, keys up to 64 chars, values up to 512 chars.
    """

    multiagent: Optional[BetaManagedAgentsBedrockMultiagentCoordinatorParams]
    """Multiagent orchestration configuration.

    Amazon Bedrock supports only the `coordinator` type: a request with any other
    type fails with a 400 error.
    """

    skills: Optional[Iterable[BetaManagedAgentsSandboxSkillParams]]
    """Folders of skills available to the agent.

    Maximum 20. Null is treated as an empty array.
    """

    system: Optional[str]
    """System prompt for the agent."""

    tools: Optional[Iterable[BetaManagedAgentsBedrockAgentToolParams]]
    """Tool configurations available to the agent.

    Maximum 128. Null is treated as an empty array. `web_fetch` and `web_search` are
    not supported on Amazon Bedrock: a `configs` entry that names either fails with
    a 400 error.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
    header.
    """


Model: TypeAlias = Union[str, BetaManagedAgentsBedrockModelConfigParams]
"""Model identifier.

Amazon Bedrock takes an inference profile ID, such as `us.anthropic.claude-sonnet-5-5`. The prefix of the ID, such as `us.`, `eu.` or `global.`, decides where the model runs. Amazon Bedrock refuses these with a 400 error: a Claude model name (`claude-sonnet-5-5`), an ID with no geography prefix (`anthropic.claude-sonnet-5-5`) and an inference profile ARN. Send the inference profile ID as a string, or as `id` in an object.
"""
