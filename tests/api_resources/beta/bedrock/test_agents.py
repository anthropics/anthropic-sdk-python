from __future__ import annotations

import os
from typing import Any, cast

import pytest

from anthropic import Anthropic, AsyncAnthropic
from tests.utils import assert_matches_type
from anthropic._utils import parse_datetime
from anthropic.pagination import SyncPageCursor, AsyncPageCursor
from anthropic.types.beta.bedrock import (
    BetaManagedAgentsBedrockAgent,
    BetaManagedAgentsBedrockAgentListItem,
)
from anthropic.resources.beta.bedrock.bedrock import Bedrock, AsyncBedrock

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class TestAgents:
    parametrize = pytest.mark.parametrize("client", [False, True], indirect=True, ids=["loose", "strict"])

    @parametrize
    def test_method_create(self, client: Anthropic) -> None:
        agent = Bedrock(client).agents.create(
            execution_identity={
                "role_arn": "arn:aws:iam::111122223333:role/ExampleAgentRole",
                "type": "aws_role",
            },
            model="us.anthropic.claude-sonnet-5-5",
            name="My First Agent",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    def test_method_create_with_all_params(self, client: Anthropic) -> None:
        agent = Bedrock(client).agents.create(
            execution_identity={
                "role_arn": "arn:aws:iam::111122223333:role/ExampleAgentRole",
                "type": "aws_role",
            },
            model="us.anthropic.claude-sonnet-5-5",
            name="My First Agent",
            description="A general-purpose starter agent.",
            mcp_servers=[
                {
                    "gateway_arn": "arn:aws:bedrock-agentcore:us-east-1:111122223333:gateway/example-gateway-a1b2c3d4e5",
                    "name": "example-mcp",
                    "type": "aws_agentcore_gateway",
                }
            ],
            metadata={"foo": "bar"},
            multiagent={
                "agents": ["agent_011CZkYqphY8vELVzwCUpqiQ", {"type": "self"}],
                "type": "coordinator",
            },
            skills=[
                {
                    "path": "/workspace/skills",
                    "type": "sandbox_path",
                }
            ],
            system="You are a general-purpose agent that can research, write code, run commands, and use connected tools to complete the user's task end to end.",
            tools=[
                {
                    "type": "agent_toolset_20260401",
                    "configs": [
                        {
                            "name": "bash",
                            "enabled": True,
                            "permission_policy": {"type": "always_allow"},
                            "type": "bash",
                        }
                    ],
                    "default_config": {
                        "enabled": True,
                        "permission_policy": {"type": "always_allow"},
                    },
                }
            ],
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    def test_raw_response_create(self, client: Anthropic) -> None:
        response = Bedrock(client).agents.with_raw_response.create(
            execution_identity={
                "role_arn": "arn:aws:iam::111122223333:role/ExampleAgentRole",
                "type": "aws_role",
            },
            model="us.anthropic.claude-sonnet-5-5",
            name="My First Agent",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        agent = response.parse()
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    def test_streaming_response_create(self, client: Anthropic) -> None:
        with Bedrock(client).agents.with_streaming_response.create(
            execution_identity={
                "role_arn": "arn:aws:iam::111122223333:role/ExampleAgentRole",
                "type": "aws_role",
            },
            model="us.anthropic.claude-sonnet-5-5",
            name="My First Agent",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            agent = response.parse()
            assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_method_retrieve(self, client: Anthropic) -> None:
        agent = Bedrock(client).agents.retrieve(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    def test_method_retrieve_with_all_params(self, client: Anthropic) -> None:
        agent = Bedrock(client).agents.retrieve(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            version=0,
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    def test_raw_response_retrieve(self, client: Anthropic) -> None:
        response = Bedrock(client).agents.with_raw_response.retrieve(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        agent = response.parse()
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    def test_streaming_response_retrieve(self, client: Anthropic) -> None:
        with Bedrock(client).agents.with_streaming_response.retrieve(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            agent = response.parse()
            assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_retrieve(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `agent_id` but received ''"):
            Bedrock(client).agents.with_raw_response.retrieve(
                agent_id="",
            )

    @parametrize
    def test_method_update(self, client: Anthropic) -> None:
        agent = Bedrock(client).agents.update(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    def test_method_update_with_all_params(self, client: Anthropic) -> None:
        agent = Bedrock(client).agents.update(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            description="description",
            mcp_servers=[
                {
                    "gateway_arn": "arn:aws:bedrock-agentcore:us-east-1:111122223333:gateway/example-gateway-a1b2c3d4e5",
                    "name": "example-mcp",
                    "type": "aws_agentcore_gateway",
                }
            ],
            metadata={"foo": "string"},
            model={
                "id": "us.anthropic.claude-sonnet-5-5",
                "effort": "low",
            },
            multiagent={
                "agents": ["agent_011CZkYqphY8vELVzwCUpqiQ", {"type": "self"}],
                "type": "coordinator",
            },
            name="x",
            skills=[
                {
                    "path": "/workspace/skills",
                    "type": "sandbox_path",
                }
            ],
            system="You are a general-purpose agent that can research, write code, run commands, and use connected tools to complete the user's task end to end.",
            tools=[
                {
                    "type": "agent_toolset_20260401",
                    "configs": [
                        {
                            "name": "bash",
                            "enabled": True,
                            "permission_policy": {"type": "always_allow"},
                            "type": "bash",
                        }
                    ],
                    "default_config": {
                        "enabled": True,
                        "permission_policy": {"type": "always_allow"},
                    },
                }
            ],
            version=1,
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    def test_raw_response_update(self, client: Anthropic) -> None:
        response = Bedrock(client).agents.with_raw_response.update(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        agent = response.parse()
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    def test_streaming_response_update(self, client: Anthropic) -> None:
        with Bedrock(client).agents.with_streaming_response.update(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            agent = response.parse()
            assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_update(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `agent_id` but received ''"):
            Bedrock(client).agents.with_raw_response.update(
                agent_id="",
            )

    @parametrize
    def test_method_list(self, client: Anthropic) -> None:
        agent = Bedrock(client).agents.list(
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(SyncPageCursor[BetaManagedAgentsBedrockAgentListItem], agent, path=["response"])

    @parametrize
    def test_method_list_with_all_params(self, client: Anthropic) -> None:
        agent = Bedrock(client).agents.list(
            created_at_gte=parse_datetime("2019-12-27T18:11:19.117Z"),
            created_at_lte=parse_datetime("2019-12-27T18:11:19.117Z"),
            include_archived=True,
            limit=0,
            page="page",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(SyncPageCursor[BetaManagedAgentsBedrockAgentListItem], agent, path=["response"])

    @parametrize
    def test_raw_response_list(self, client: Anthropic) -> None:
        response = Bedrock(client).agents.with_raw_response.list(
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        agent = response.parse()
        assert_matches_type(SyncPageCursor[BetaManagedAgentsBedrockAgentListItem], agent, path=["response"])

    @parametrize
    def test_streaming_response_list(self, client: Anthropic) -> None:
        with Bedrock(client).agents.with_streaming_response.list(
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            agent = response.parse()
            assert_matches_type(SyncPageCursor[BetaManagedAgentsBedrockAgentListItem], agent, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_method_archive(self, client: Anthropic) -> None:
        agent = Bedrock(client).agents.archive(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    def test_method_archive_with_all_params(self, client: Anthropic) -> None:
        agent = Bedrock(client).agents.archive(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    def test_raw_response_archive(self, client: Anthropic) -> None:
        response = Bedrock(client).agents.with_raw_response.archive(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        agent = response.parse()
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    def test_streaming_response_archive(self, client: Anthropic) -> None:
        with Bedrock(client).agents.with_streaming_response.archive(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            agent = response.parse()
            assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_archive(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `agent_id` but received ''"):
            Bedrock(client).agents.with_raw_response.archive(
                agent_id="",
            )


class TestAsyncAgents:
    parametrize = pytest.mark.parametrize(
        "async_client", [False, True, {"http_client": "aiohttp"}], indirect=True, ids=["loose", "strict", "aiohttp"]
    )

    @parametrize
    async def test_method_create(self, async_client: AsyncAnthropic) -> None:
        agent = await AsyncBedrock(async_client).agents.create(
            execution_identity={
                "role_arn": "arn:aws:iam::111122223333:role/ExampleAgentRole",
                "type": "aws_role",
            },
            model="us.anthropic.claude-sonnet-5-5",
            name="My First Agent",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    async def test_method_create_with_all_params(self, async_client: AsyncAnthropic) -> None:
        agent = await AsyncBedrock(async_client).agents.create(
            execution_identity={
                "role_arn": "arn:aws:iam::111122223333:role/ExampleAgentRole",
                "type": "aws_role",
            },
            model="us.anthropic.claude-sonnet-5-5",
            name="My First Agent",
            description="A general-purpose starter agent.",
            mcp_servers=[
                {
                    "gateway_arn": "arn:aws:bedrock-agentcore:us-east-1:111122223333:gateway/example-gateway-a1b2c3d4e5",
                    "name": "example-mcp",
                    "type": "aws_agentcore_gateway",
                }
            ],
            metadata={"foo": "bar"},
            multiagent={
                "agents": ["agent_011CZkYqphY8vELVzwCUpqiQ", {"type": "self"}],
                "type": "coordinator",
            },
            skills=[
                {
                    "path": "/workspace/skills",
                    "type": "sandbox_path",
                }
            ],
            system="You are a general-purpose agent that can research, write code, run commands, and use connected tools to complete the user's task end to end.",
            tools=[
                {
                    "type": "agent_toolset_20260401",
                    "configs": [
                        {
                            "name": "bash",
                            "enabled": True,
                            "permission_policy": {"type": "always_allow"},
                            "type": "bash",
                        }
                    ],
                    "default_config": {
                        "enabled": True,
                        "permission_policy": {"type": "always_allow"},
                    },
                }
            ],
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    async def test_raw_response_create(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).agents.with_raw_response.create(
            execution_identity={
                "role_arn": "arn:aws:iam::111122223333:role/ExampleAgentRole",
                "type": "aws_role",
            },
            model="us.anthropic.claude-sonnet-5-5",
            name="My First Agent",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        agent = await response.parse()
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    async def test_streaming_response_create(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).agents.with_streaming_response.create(
            execution_identity={
                "role_arn": "arn:aws:iam::111122223333:role/ExampleAgentRole",
                "type": "aws_role",
            },
            model="us.anthropic.claude-sonnet-5-5",
            name="My First Agent",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            agent = await response.parse()
            assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_method_retrieve(self, async_client: AsyncAnthropic) -> None:
        agent = await AsyncBedrock(async_client).agents.retrieve(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    async def test_method_retrieve_with_all_params(self, async_client: AsyncAnthropic) -> None:
        agent = await AsyncBedrock(async_client).agents.retrieve(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            version=0,
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    async def test_raw_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).agents.with_raw_response.retrieve(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        agent = await response.parse()
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    async def test_streaming_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).agents.with_streaming_response.retrieve(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            agent = await response.parse()
            assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_retrieve(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `agent_id` but received ''"):
            await AsyncBedrock(async_client).agents.with_raw_response.retrieve(
                agent_id="",
            )

    @parametrize
    async def test_method_update(self, async_client: AsyncAnthropic) -> None:
        agent = await AsyncBedrock(async_client).agents.update(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    async def test_method_update_with_all_params(self, async_client: AsyncAnthropic) -> None:
        agent = await AsyncBedrock(async_client).agents.update(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            description="description",
            mcp_servers=[
                {
                    "gateway_arn": "arn:aws:bedrock-agentcore:us-east-1:111122223333:gateway/example-gateway-a1b2c3d4e5",
                    "name": "example-mcp",
                    "type": "aws_agentcore_gateway",
                }
            ],
            metadata={"foo": "string"},
            model={
                "id": "us.anthropic.claude-sonnet-5-5",
                "effort": "low",
            },
            multiagent={
                "agents": ["agent_011CZkYqphY8vELVzwCUpqiQ", {"type": "self"}],
                "type": "coordinator",
            },
            name="x",
            skills=[
                {
                    "path": "/workspace/skills",
                    "type": "sandbox_path",
                }
            ],
            system="You are a general-purpose agent that can research, write code, run commands, and use connected tools to complete the user's task end to end.",
            tools=[
                {
                    "type": "agent_toolset_20260401",
                    "configs": [
                        {
                            "name": "bash",
                            "enabled": True,
                            "permission_policy": {"type": "always_allow"},
                            "type": "bash",
                        }
                    ],
                    "default_config": {
                        "enabled": True,
                        "permission_policy": {"type": "always_allow"},
                    },
                }
            ],
            version=1,
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    async def test_raw_response_update(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).agents.with_raw_response.update(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        agent = await response.parse()
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    async def test_streaming_response_update(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).agents.with_streaming_response.update(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            agent = await response.parse()
            assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_update(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `agent_id` but received ''"):
            await AsyncBedrock(async_client).agents.with_raw_response.update(
                agent_id="",
            )

    @parametrize
    async def test_method_list(self, async_client: AsyncAnthropic) -> None:
        agent = await AsyncBedrock(async_client).agents.list(
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(AsyncPageCursor[BetaManagedAgentsBedrockAgentListItem], agent, path=["response"])

    @parametrize
    async def test_method_list_with_all_params(self, async_client: AsyncAnthropic) -> None:
        agent = await AsyncBedrock(async_client).agents.list(
            created_at_gte=parse_datetime("2019-12-27T18:11:19.117Z"),
            created_at_lte=parse_datetime("2019-12-27T18:11:19.117Z"),
            include_archived=True,
            limit=0,
            page="page",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(AsyncPageCursor[BetaManagedAgentsBedrockAgentListItem], agent, path=["response"])

    @parametrize
    async def test_raw_response_list(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).agents.with_raw_response.list(
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        agent = await response.parse()
        assert_matches_type(AsyncPageCursor[BetaManagedAgentsBedrockAgentListItem], agent, path=["response"])

    @parametrize
    async def test_streaming_response_list(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).agents.with_streaming_response.list(
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            agent = await response.parse()
            assert_matches_type(AsyncPageCursor[BetaManagedAgentsBedrockAgentListItem], agent, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_method_archive(self, async_client: AsyncAnthropic) -> None:
        agent = await AsyncBedrock(async_client).agents.archive(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    async def test_method_archive_with_all_params(self, async_client: AsyncAnthropic) -> None:
        agent = await AsyncBedrock(async_client).agents.archive(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    async def test_raw_response_archive(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).agents.with_raw_response.archive(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        agent = await response.parse()
        assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

    @parametrize
    async def test_streaming_response_archive(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).agents.with_streaming_response.archive(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            agent = await response.parse()
            assert_matches_type(BetaManagedAgentsBedrockAgent, agent, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_archive(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `agent_id` but received ''"):
            await AsyncBedrock(async_client).agents.with_raw_response.archive(
                agent_id="",
            )
