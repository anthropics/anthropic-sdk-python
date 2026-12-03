from __future__ import annotations

from typing import Dict, List, Union, Iterable, Optional
from typing_extensions import Required, TypeAlias, TypedDict

from ...anthropic_beta_param import AnthropicBetaParam
from ..beta_managed_agents_agent_params import BetaManagedAgentsAgentParams
from ..beta_managed_agents_budget_limit_param import BetaManagedAgentsBudgetLimitParam
from .beta_managed_agents_bedrock_session_resource_params import BetaManagedAgentsBedrockSessionResourceParams
from ..beta_managed_agents_aws_role_execution_identity_params import BetaManagedAgentsAWSRoleExecutionIdentityParams
from .beta_managed_agents_bedrock_agent_with_overrides_params import BetaManagedAgentsBedrockAgentWithOverridesParams
from .sessions.beta_managed_agents_bedrock_user_message_event_params import (
    BetaManagedAgentsBedrockUserMessageEventParams,
)

__all__ = ["BedrockSessionCreateParams", "Agent"]


class BedrockSessionCreateParams(TypedDict, total=False):
    agent: Required[Agent]
    """Agent identifier.

    Accepts the `agent` ID string, which pins the latest version for the session, or
    an `agent` object with both id and version specified.
    """

    environment_id: Required[str]
    """ARN of the sandbox where the session's built-in tools run.

    Up to 2048 printable ASCII characters, with no space and no `#`.
    """

    budget: BetaManagedAgentsBudgetLimitParam
    """Enforced spend ceiling for the session.

    Omit to create an uncapped session. Every model the session can run (the agent's
    model and the model of each agent in its `multiagent` roster) must have a list
    price, or the request fails with a 400 error. If the service does not support
    this field, the request fails with a 400 error that says `budget` is an unknown
    field, and the session is not created. A retry does not help. A session created
    without this field has no spend ceiling, so send the request again without it
    only if you accept that.
    """

    execution_identity: BetaManagedAgentsAWSRoleExecutionIdentityParams
    """
    The IAM role that the session runs as, in your account, as an object:
    `{"type": "aws_role", "role_arn": "<role ARN>"}`. It is not the execution role
    of the sandbox that `environment_id` names. `role_arn` is the older name for
    this field. New code uses this field. A request with both fails with a 400
    error. If the agent has a list of allowed roles, which no response shows, the
    role must be in that list, also when the session takes the agent's role, or the
    request fails with a 400 error. If that happens, use a new agent, which has no
    list.

    If you sign in as an IAM role, name the role here. If you leave out this field
    and `role_arn`, Amazon Bedrock can add a role, the session can take the agent's
    `execution_identity`, or the request can fail with a 400 error. To be sure of
    the role, name it.

    If you signed in through an identity provider (`person_actor`), you cannot name
    a role: a request that holds this field or `role_arn` fails. Amazon Bedrock can
    also refuse every agent operation, such as create agent and list agents. Leave
    out this field and `role_arn`, and send in `agent` only the ID of an agent that
    has an `execution_identity`. Only a caller that signs in as an IAM role can
    create that agent and give you its ID. The session runs as the agent's role. A
    create-session request on an agent with no role fails with a 400 error.
    """

    initial_events: Optional[Iterable[BetaManagedAgentsBedrockUserMessageEventParams]]
    """Initial events to send to the `session` at creation, processed in order.

    Supports only `user.message` events. Maximum 50 events. Null is treated as
    absent.
    """

    metadata: Dict[str, str]
    """Arbitrary key-value metadata attached to the session.

    Maximum 16 pairs, keys up to 64 chars, values up to 512 chars.
    """

    resources: Optional[Iterable[BetaManagedAgentsBedrockSessionResourceParams]]
    """Resources for the session's sandbox.

    Maximum 8 `memory_store` entries, and 20 of the other types together. Null is
    treated as absent.
    """

    role_arn: str
    """IAM role the session runs as, in your account.

    Up to 2048 characters. This is the older name for `execution_identity`, and
    every rule in that field's text applies to it. A request with both fields fails
    with a 400 error. An empty string does not leave this field out: the request
    fails with a 400 error.
    """

    title: Optional[str]
    """Human-readable session title."""

    working_directory: Optional[str]
    """Absolute path in the sandbox where the session's built-in tools start.

    Up to 1024 printable ASCII characters, with no ".." segment. Defaults to
    `/mnt/workspace`, which null and an empty string also select.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
    header.
    """


Agent: TypeAlias = Union[str, BetaManagedAgentsAgentParams, BetaManagedAgentsBedrockAgentWithOverridesParams]
"""Agent identifier.

Accepts the `agent` ID string, which pins the latest version for the session, or an `agent` object with both id and version specified.
"""
