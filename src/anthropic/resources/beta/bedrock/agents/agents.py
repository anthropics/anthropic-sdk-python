from __future__ import annotations

from typing import Dict, List, Union, Iterable, Optional
from datetime import datetime
from itertools import chain

import httpx2

from .versions import (
    BedrockVersions,
    AsyncBedrockVersions,
    BedrockVersionsWithRawResponse,
    AsyncBedrockVersionsWithRawResponse,
    BedrockVersionsWithStreamingResponse,
    AsyncBedrockVersionsWithStreamingResponse,
)
from ....._types import Body, Omit, Query, Headers, NotGiven, omit, not_given
from ....._utils import is_given, path_template, strip_not_given
from ....._compat import cached_property
from ....._resource import SyncAPIResource, AsyncAPIResource
from ....._response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from .....pagination import SyncPageCursor, AsyncPageCursor
from .....types.beta import BetaManagedAgentsAWSRoleExecutionIdentityParams
from ....._base_client import AsyncPaginator, make_request_options
from .....types.beta.bedrock import (
    BetaManagedAgentsBedrockMultiagentCoordinatorParams,
    bedrock_agent_create_params,
    bedrock_agent_update_params,
)
from .....types.anthropic_beta_param import AnthropicBetaParam
from .....types.beta.bedrock.beta_managed_agents_bedrock_agent import BetaManagedAgentsBedrockAgent
from .....types.beta.bedrock.beta_managed_agents_sandbox_skill_params import BetaManagedAgentsSandboxSkillParams
from .....types.beta.bedrock.beta_managed_agents_bedrock_agent_list_item import BetaManagedAgentsBedrockAgentListItem
from .....types.beta.bedrock.beta_managed_agents_bedrock_agent_tool_params import (
    BetaManagedAgentsBedrockAgentToolParams,
)
from .....types.beta.beta_managed_agents_aws_role_execution_identity_params import (
    BetaManagedAgentsAWSRoleExecutionIdentityParams,
)
from .....types.beta.bedrock.beta_managed_agents_bedrock_multiagent_coordinator_params import (
    BetaManagedAgentsBedrockMultiagentCoordinatorParams,
)
from .....types.beta.bedrock.beta_managed_agents_aws_agent_core_gateway_mcp_server_params import (
    BetaManagedAgentsAWSAgentCoreGatewayMCPServerParams,
)

__all__ = ["BedrockAgents", "AsyncBedrockAgents"]


class BedrockAgents(SyncAPIResource):
    @cached_property
    def versions(self) -> BedrockVersions:
        return BedrockVersions(self._client)

    @cached_property
    def with_raw_response(self) -> BedrockAgentsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return BedrockAgentsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> BedrockAgentsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return BedrockAgentsWithStreamingResponse(self)

    def create(
        self,
        *,
        execution_identity: BetaManagedAgentsAWSRoleExecutionIdentityParams,
        model: bedrock_agent_create_params.Model,
        name: str,
        description: Optional[str] | Omit = omit,
        mcp_servers: Optional[Iterable[BetaManagedAgentsAWSAgentCoreGatewayMCPServerParams]] | Omit = omit,
        metadata: Dict[str, str] | Omit = omit,
        multiagent: Optional[BetaManagedAgentsBedrockMultiagentCoordinatorParams] | Omit = omit,
        skills: Optional[Iterable[BetaManagedAgentsSandboxSkillParams]] | Omit = omit,
        system: Optional[str] | Omit = omit,
        tools: Optional[Iterable[BetaManagedAgentsBedrockAgentToolParams]] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockAgent:
        """
        Create Agent

        Args:
          execution_identity: The IAM role, in your account, that a session of this agent can take when its
              create-session request names no role (see the text of `execution_identity` on
              create session), as an object: `{"type": "aws_role", "role_arn": "<role ARN>"}`.
              This field is required: if a create-agent request names no role, or an empty
              one, Amazon Bedrock refuses it with a 400 error. The role cannot be set, changed
              or removed after the agent is created: a different role needs a new agent. This
              field does not limit the roles of the agent's sessions: a create-session request
              can name another role. It is not the execution role of the session's sandbox.
              Only a caller that signs in as an IAM role can send a role, so only such a
              caller can create an agent.

          model: Model identifier. Amazon Bedrock takes an inference profile ID, such as
              `us.anthropic.claude-sonnet-5-5`. The prefix of the ID, such as `us.`, `eu.` or
              `global.`, decides where the model runs. Amazon Bedrock refuses these with a 400
              error: a Claude model name (`claude-sonnet-5-5`), an ID with no geography prefix
              (`anthropic.claude-sonnet-5-5`) and an inference profile ARN. Send the inference
              profile ID as a string, or as `id` in an object.

          name: Human-readable name for the agent.

          description: Description of what the agent does.

          mcp_servers: MCP servers this agent connects to. Maximum 20. Names must be unique within the
              array. Every server must be referenced by an `mcp_toolset` in `tools`;
              unreferenced servers are rejected. Null is treated as an empty array.

          metadata: Arbitrary key-value metadata. Maximum 16 pairs, keys up to 64 chars, values up
              to 512 chars.

          multiagent: Multiagent orchestration configuration. Amazon Bedrock supports only the
              `coordinator` type: a request with any other type fails with a 400 error.

          skills: Folders of skills available to the agent. Maximum 20. Null is treated as an
              empty array.

          system: System prompt for the agent.

          tools: Tool configurations available to the agent. Maximum 128. Null is treated as an
              empty array. `web_fetch` and `web_search` are not supported on Amazon Bedrock: a
              `configs` entry that names either fails with a 400 error.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["managed-agents-2026-04-01"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "managed-agents-2026-04-01", **(extra_headers or {})}
        return self._post(
            "/v1/agents",
            body={
                "execution_identity": execution_identity,
                "model": model,
                "name": name,
                "description": description,
                "mcp_servers": mcp_servers,
                "metadata": metadata,
                "multiagent": multiagent,
                "skills": skills,
                "system": system,
                "tools": tools,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.agents.create",
                span_route="/v1/agents",
                span_created_id="gen_ai.agent.id",
            ),
            cast_to=BetaManagedAgentsBedrockAgent,
        )

    def retrieve(
        self,
        agent_id: str,
        *,
        version: int | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockAgent:
        """
        Get Agent

        Args:
          agent_id: Unique identifier of the agent to retrieve.

          version: Agent version. Omit for the most recent version. Must be at least 1 if
              specified.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not agent_id:
            raise ValueError(f"Expected a non-empty value for `agent_id` but received {agent_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["managed-agents-2026-04-01"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "managed-agents-2026-04-01", **(extra_headers or {})}
        return self._get(
            path_template("/v1/agents/{agent_id}", agent_id=agent_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={"version": version},
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.agents.retrieve",
                span_route="/v1/agents/{agent_id}",
                span_attributes={"gen_ai.agent.id": agent_id},
            ),
            cast_to=BetaManagedAgentsBedrockAgent,
        )

    def update(
        self,
        agent_id: str,
        *,
        description: Optional[str] | Omit = omit,
        mcp_servers: Optional[Iterable[BetaManagedAgentsAWSAgentCoreGatewayMCPServerParams]] | Omit = omit,
        metadata: Optional[Dict[str, Optional[str]]] | Omit = omit,
        model: bedrock_agent_update_params.Model | Omit = omit,
        multiagent: Optional[BetaManagedAgentsBedrockMultiagentCoordinatorParams] | Omit = omit,
        name: str | Omit = omit,
        skills: Optional[Iterable[BetaManagedAgentsSandboxSkillParams]] | Omit = omit,
        system: Optional[str] | Omit = omit,
        tools: Optional[Iterable[BetaManagedAgentsBedrockAgentToolParams]] | Omit = omit,
        version: Optional[int] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockAgent:
        """
        Update Agent

        Args:
          agent_id: Unique identifier of the agent to update.

          description: Description. Omit to preserve; send null to clear.

          mcp_servers: MCP servers. Full replacement. Omit to preserve; send empty array or `null` to
              clear. Names must be unique. Maximum 20. Every server must be referenced by an
              `mcp_toolset` in the agent's resulting `tools`; unreferenced servers are
              rejected.

          metadata: Changes to the metadata. Set a key to a string to add or replace it, or to null
              to delete it. Omit this field to keep the metadata as it is. Do not set the
              whole field to null. It does not clear the metadata: the service either ignores
              the null or fails the request with a 400 error and saves nothing. To clear the
              metadata, set each key to null. The stored metadata is limited to 16 keys (up to
              64 characters each) with values up to 512 characters.

          model: Model identifier. Amazon Bedrock takes an inference profile ID, such as
              `us.anthropic.claude-sonnet-5-5`. The prefix of the ID, such as `us.`, `eu.` or
              `global.`, decides where the model runs. Amazon Bedrock refuses these with a 400
              error: a Claude model name (`claude-sonnet-5-5`), an ID with no geography prefix
              (`anthropic.claude-sonnet-5-5`) and an inference profile ARN. Send the inference
              profile ID as a string, or as `id` in an object. Full replacement. Omit to
              preserve. Cannot be cleared.

          multiagent: Multiagent orchestration configuration. Amazon Bedrock supports only the
              `coordinator` type: a request with any other type fails with a 400 error. Full
              replacement. Omit to preserve; send null to clear.

          name: Human-readable name. Must be non-empty. Omit to preserve. Cannot be cleared.

          skills: Folders of skills. Full replacement. Omit to preserve; send empty array or null
              to clear. Maximum 20.

          system: System prompt. Omit to preserve; send null to clear.

          tools: Tool configurations available to the agent. Full replacement. Omit to preserve;
              send empty array or null to clear. Maximum 128. `web_fetch` and `web_search` are
              not supported on Amazon Bedrock: a `configs` entry that names either fails with
              a 400 error.

          version: The agent's current version, used to prevent concurrent overwrites. Obtain this
              value from a create or retrieve response. Must be at least 1 if specified. When
              supplied, the request fails if it does not match the server's current version;
              omit, or send null, to apply the update unconditionally.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not agent_id:
            raise ValueError(f"Expected a non-empty value for `agent_id` but received {agent_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["managed-agents-2026-04-01"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "managed-agents-2026-04-01", **(extra_headers or {})}
        return self._post(
            path_template("/v1/agents/{agent_id}", agent_id=agent_id),
            body={
                "description": description,
                "mcp_servers": mcp_servers,
                "metadata": metadata,
                "model": model,
                "multiagent": multiagent,
                "name": name,
                "skills": skills,
                "system": system,
                "tools": tools,
                "version": version,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.agents.update",
                span_route="/v1/agents/{agent_id}",
                span_attributes={"gen_ai.agent.id": agent_id},
            ),
            cast_to=BetaManagedAgentsBedrockAgent,
        )

    def list(
        self,
        *,
        created_at_gte: Union[str, datetime] | Omit = omit,
        created_at_lte: Union[str, datetime] | Omit = omit,
        include_archived: bool | Omit = omit,
        limit: int | Omit = omit,
        page: str | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> SyncPageCursor[BetaManagedAgentsBedrockAgentListItem]:
        """
        List Agents

        Args:
          created_at_gte: Return agents created at or after this time (inclusive).

          created_at_lte: Return agents created at or before this time (inclusive).

          include_archived: Include archived agents in results. Defaults to false.

          limit: Maximum results per page. Default 20, maximum 100.

          page: Opaque pagination cursor from a previous response.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["managed-agents-2026-04-01"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "managed-agents-2026-04-01", **(extra_headers or {})}
        return self._get_api_list(
            "/v1/agents",
            page=SyncPageCursor[BetaManagedAgentsBedrockAgentListItem],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "created_at[gte]": created_at_gte,
                    "created_at[lte]": created_at_lte,
                    "include_archived": include_archived,
                    "limit": limit,
                    "page": page,
                },
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.agents.list",
                span_route="/v1/agents",
            ),
            model=BetaManagedAgentsBedrockAgentListItem,
        )

    def archive(
        self,
        agent_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockAgent:
        """
        Archive Agent

        Args:
          agent_id: Unique identifier of the agent to archive.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not agent_id:
            raise ValueError(f"Expected a non-empty value for `agent_id` but received {agent_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["managed-agents-2026-04-01"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "managed-agents-2026-04-01", **(extra_headers or {})}
        return self._post(
            path_template("/v1/agents/{agent_id}/archive", agent_id=agent_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.agents.archive",
                span_route="/v1/agents/{agent_id}/archive",
                span_attributes={"gen_ai.agent.id": agent_id},
            ),
            cast_to=BetaManagedAgentsBedrockAgent,
        )


class AsyncBedrockAgents(AsyncAPIResource):
    @cached_property
    def versions(self) -> AsyncBedrockVersions:
        return AsyncBedrockVersions(self._client)

    @cached_property
    def with_raw_response(self) -> AsyncBedrockAgentsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncBedrockAgentsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncBedrockAgentsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncBedrockAgentsWithStreamingResponse(self)

    async def create(
        self,
        *,
        execution_identity: BetaManagedAgentsAWSRoleExecutionIdentityParams,
        model: bedrock_agent_create_params.Model,
        name: str,
        description: Optional[str] | Omit = omit,
        mcp_servers: Optional[Iterable[BetaManagedAgentsAWSAgentCoreGatewayMCPServerParams]] | Omit = omit,
        metadata: Dict[str, str] | Omit = omit,
        multiagent: Optional[BetaManagedAgentsBedrockMultiagentCoordinatorParams] | Omit = omit,
        skills: Optional[Iterable[BetaManagedAgentsSandboxSkillParams]] | Omit = omit,
        system: Optional[str] | Omit = omit,
        tools: Optional[Iterable[BetaManagedAgentsBedrockAgentToolParams]] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockAgent:
        """
        Create Agent

        Args:
          execution_identity: The IAM role, in your account, that a session of this agent can take when its
              create-session request names no role (see the text of `execution_identity` on
              create session), as an object: `{"type": "aws_role", "role_arn": "<role ARN>"}`.
              This field is required: if a create-agent request names no role, or an empty
              one, Amazon Bedrock refuses it with a 400 error. The role cannot be set, changed
              or removed after the agent is created: a different role needs a new agent. This
              field does not limit the roles of the agent's sessions: a create-session request
              can name another role. It is not the execution role of the session's sandbox.
              Only a caller that signs in as an IAM role can send a role, so only such a
              caller can create an agent.

          model: Model identifier. Amazon Bedrock takes an inference profile ID, such as
              `us.anthropic.claude-sonnet-5-5`. The prefix of the ID, such as `us.`, `eu.` or
              `global.`, decides where the model runs. Amazon Bedrock refuses these with a 400
              error: a Claude model name (`claude-sonnet-5-5`), an ID with no geography prefix
              (`anthropic.claude-sonnet-5-5`) and an inference profile ARN. Send the inference
              profile ID as a string, or as `id` in an object.

          name: Human-readable name for the agent.

          description: Description of what the agent does.

          mcp_servers: MCP servers this agent connects to. Maximum 20. Names must be unique within the
              array. Every server must be referenced by an `mcp_toolset` in `tools`;
              unreferenced servers are rejected. Null is treated as an empty array.

          metadata: Arbitrary key-value metadata. Maximum 16 pairs, keys up to 64 chars, values up
              to 512 chars.

          multiagent: Multiagent orchestration configuration. Amazon Bedrock supports only the
              `coordinator` type: a request with any other type fails with a 400 error.

          skills: Folders of skills available to the agent. Maximum 20. Null is treated as an
              empty array.

          system: System prompt for the agent.

          tools: Tool configurations available to the agent. Maximum 128. Null is treated as an
              empty array. `web_fetch` and `web_search` are not supported on Amazon Bedrock: a
              `configs` entry that names either fails with a 400 error.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["managed-agents-2026-04-01"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "managed-agents-2026-04-01", **(extra_headers or {})}
        return await self._post(
            "/v1/agents",
            body={
                "execution_identity": execution_identity,
                "model": model,
                "name": name,
                "description": description,
                "mcp_servers": mcp_servers,
                "metadata": metadata,
                "multiagent": multiagent,
                "skills": skills,
                "system": system,
                "tools": tools,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.agents.create",
                span_route="/v1/agents",
                span_created_id="gen_ai.agent.id",
            ),
            cast_to=BetaManagedAgentsBedrockAgent,
        )

    async def retrieve(
        self,
        agent_id: str,
        *,
        version: int | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockAgent:
        """
        Get Agent

        Args:
          agent_id: Unique identifier of the agent to retrieve.

          version: Agent version. Omit for the most recent version. Must be at least 1 if
              specified.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not agent_id:
            raise ValueError(f"Expected a non-empty value for `agent_id` but received {agent_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["managed-agents-2026-04-01"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "managed-agents-2026-04-01", **(extra_headers or {})}
        return await self._get(
            path_template("/v1/agents/{agent_id}", agent_id=agent_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={"version": version},
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.agents.retrieve",
                span_route="/v1/agents/{agent_id}",
                span_attributes={"gen_ai.agent.id": agent_id},
            ),
            cast_to=BetaManagedAgentsBedrockAgent,
        )

    async def update(
        self,
        agent_id: str,
        *,
        description: Optional[str] | Omit = omit,
        mcp_servers: Optional[Iterable[BetaManagedAgentsAWSAgentCoreGatewayMCPServerParams]] | Omit = omit,
        metadata: Optional[Dict[str, Optional[str]]] | Omit = omit,
        model: bedrock_agent_update_params.Model | Omit = omit,
        multiagent: Optional[BetaManagedAgentsBedrockMultiagentCoordinatorParams] | Omit = omit,
        name: str | Omit = omit,
        skills: Optional[Iterable[BetaManagedAgentsSandboxSkillParams]] | Omit = omit,
        system: Optional[str] | Omit = omit,
        tools: Optional[Iterable[BetaManagedAgentsBedrockAgentToolParams]] | Omit = omit,
        version: Optional[int] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockAgent:
        """
        Update Agent

        Args:
          agent_id: Unique identifier of the agent to update.

          description: Description. Omit to preserve; send null to clear.

          mcp_servers: MCP servers. Full replacement. Omit to preserve; send empty array or `null` to
              clear. Names must be unique. Maximum 20. Every server must be referenced by an
              `mcp_toolset` in the agent's resulting `tools`; unreferenced servers are
              rejected.

          metadata: Changes to the metadata. Set a key to a string to add or replace it, or to null
              to delete it. Omit this field to keep the metadata as it is. Do not set the
              whole field to null. It does not clear the metadata: the service either ignores
              the null or fails the request with a 400 error and saves nothing. To clear the
              metadata, set each key to null. The stored metadata is limited to 16 keys (up to
              64 characters each) with values up to 512 characters.

          model: Model identifier. Amazon Bedrock takes an inference profile ID, such as
              `us.anthropic.claude-sonnet-5-5`. The prefix of the ID, such as `us.`, `eu.` or
              `global.`, decides where the model runs. Amazon Bedrock refuses these with a 400
              error: a Claude model name (`claude-sonnet-5-5`), an ID with no geography prefix
              (`anthropic.claude-sonnet-5-5`) and an inference profile ARN. Send the inference
              profile ID as a string, or as `id` in an object. Full replacement. Omit to
              preserve. Cannot be cleared.

          multiagent: Multiagent orchestration configuration. Amazon Bedrock supports only the
              `coordinator` type: a request with any other type fails with a 400 error. Full
              replacement. Omit to preserve; send null to clear.

          name: Human-readable name. Must be non-empty. Omit to preserve. Cannot be cleared.

          skills: Folders of skills. Full replacement. Omit to preserve; send empty array or null
              to clear. Maximum 20.

          system: System prompt. Omit to preserve; send null to clear.

          tools: Tool configurations available to the agent. Full replacement. Omit to preserve;
              send empty array or null to clear. Maximum 128. `web_fetch` and `web_search` are
              not supported on Amazon Bedrock: a `configs` entry that names either fails with
              a 400 error.

          version: The agent's current version, used to prevent concurrent overwrites. Obtain this
              value from a create or retrieve response. Must be at least 1 if specified. When
              supplied, the request fails if it does not match the server's current version;
              omit, or send null, to apply the update unconditionally.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not agent_id:
            raise ValueError(f"Expected a non-empty value for `agent_id` but received {agent_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["managed-agents-2026-04-01"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "managed-agents-2026-04-01", **(extra_headers or {})}
        return await self._post(
            path_template("/v1/agents/{agent_id}", agent_id=agent_id),
            body={
                "description": description,
                "mcp_servers": mcp_servers,
                "metadata": metadata,
                "model": model,
                "multiagent": multiagent,
                "name": name,
                "skills": skills,
                "system": system,
                "tools": tools,
                "version": version,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.agents.update",
                span_route="/v1/agents/{agent_id}",
                span_attributes={"gen_ai.agent.id": agent_id},
            ),
            cast_to=BetaManagedAgentsBedrockAgent,
        )

    def list(
        self,
        *,
        created_at_gte: Union[str, datetime] | Omit = omit,
        created_at_lte: Union[str, datetime] | Omit = omit,
        include_archived: bool | Omit = omit,
        limit: int | Omit = omit,
        page: str | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncPaginator[BetaManagedAgentsBedrockAgentListItem, AsyncPageCursor[BetaManagedAgentsBedrockAgentListItem]]:
        """
        List Agents

        Args:
          created_at_gte: Return agents created at or after this time (inclusive).

          created_at_lte: Return agents created at or before this time (inclusive).

          include_archived: Include archived agents in results. Defaults to false.

          limit: Maximum results per page. Default 20, maximum 100.

          page: Opaque pagination cursor from a previous response.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["managed-agents-2026-04-01"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "managed-agents-2026-04-01", **(extra_headers or {})}
        return self._get_api_list(
            "/v1/agents",
            page=AsyncPageCursor[BetaManagedAgentsBedrockAgentListItem],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "created_at[gte]": created_at_gte,
                    "created_at[lte]": created_at_lte,
                    "include_archived": include_archived,
                    "limit": limit,
                    "page": page,
                },
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.agents.list",
                span_route="/v1/agents",
            ),
            model=BetaManagedAgentsBedrockAgentListItem,
        )

    async def archive(
        self,
        agent_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockAgent:
        """
        Archive Agent

        Args:
          agent_id: Unique identifier of the agent to archive.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not agent_id:
            raise ValueError(f"Expected a non-empty value for `agent_id` but received {agent_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["managed-agents-2026-04-01"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "managed-agents-2026-04-01", **(extra_headers or {})}
        return await self._post(
            path_template("/v1/agents/{agent_id}/archive", agent_id=agent_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.agents.archive",
                span_route="/v1/agents/{agent_id}/archive",
                span_attributes={"gen_ai.agent.id": agent_id},
            ),
            cast_to=BetaManagedAgentsBedrockAgent,
        )


class BedrockAgentsWithRawResponse:
    def __init__(self, agents: BedrockAgents) -> None:
        self._agents = agents

        self.create = to_raw_response_wrapper(
            agents.create,
        )
        self.retrieve = to_raw_response_wrapper(
            agents.retrieve,
        )
        self.update = to_raw_response_wrapper(
            agents.update,
        )
        self.list = to_raw_response_wrapper(
            agents.list,
        )
        self.archive = to_raw_response_wrapper(
            agents.archive,
        )

    @cached_property
    def versions(self) -> BedrockVersionsWithRawResponse:
        return BedrockVersionsWithRawResponse(self._agents.versions)


class AsyncBedrockAgentsWithRawResponse:
    def __init__(self, agents: AsyncBedrockAgents) -> None:
        self._agents = agents

        self.create = async_to_raw_response_wrapper(
            agents.create,
        )
        self.retrieve = async_to_raw_response_wrapper(
            agents.retrieve,
        )
        self.update = async_to_raw_response_wrapper(
            agents.update,
        )
        self.list = async_to_raw_response_wrapper(
            agents.list,
        )
        self.archive = async_to_raw_response_wrapper(
            agents.archive,
        )

    @cached_property
    def versions(self) -> AsyncBedrockVersionsWithRawResponse:
        return AsyncBedrockVersionsWithRawResponse(self._agents.versions)


class BedrockAgentsWithStreamingResponse:
    def __init__(self, agents: BedrockAgents) -> None:
        self._agents = agents

        self.create = to_streamed_response_wrapper(
            agents.create,
        )
        self.retrieve = to_streamed_response_wrapper(
            agents.retrieve,
        )
        self.update = to_streamed_response_wrapper(
            agents.update,
        )
        self.list = to_streamed_response_wrapper(
            agents.list,
        )
        self.archive = to_streamed_response_wrapper(
            agents.archive,
        )

    @cached_property
    def versions(self) -> BedrockVersionsWithStreamingResponse:
        return BedrockVersionsWithStreamingResponse(self._agents.versions)


class AsyncBedrockAgentsWithStreamingResponse:
    def __init__(self, agents: AsyncBedrockAgents) -> None:
        self._agents = agents

        self.create = async_to_streamed_response_wrapper(
            agents.create,
        )
        self.retrieve = async_to_streamed_response_wrapper(
            agents.retrieve,
        )
        self.update = async_to_streamed_response_wrapper(
            agents.update,
        )
        self.list = async_to_streamed_response_wrapper(
            agents.list,
        )
        self.archive = async_to_streamed_response_wrapper(
            agents.archive,
        )

    @cached_property
    def versions(self) -> AsyncBedrockVersionsWithStreamingResponse:
        return AsyncBedrockVersionsWithStreamingResponse(self._agents.versions)
