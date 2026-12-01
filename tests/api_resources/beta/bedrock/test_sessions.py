from __future__ import annotations

import os
from typing import Any, cast

import pytest

from anthropic import Anthropic, AsyncAnthropic
from tests.utils import assert_matches_type
from anthropic._utils import parse_datetime
from anthropic.pagination import SyncBidirectionalPageCursor, AsyncBidirectionalPageCursor
from anthropic.types.beta import (
    BetaManagedAgentsDeletedSession,
)
from anthropic.types.beta.bedrock import (
    BetaManagedAgentsBedrockSession,
    BetaManagedAgentsBedrockSessionListItem,
)
from anthropic.resources.beta.bedrock.bedrock import Bedrock, AsyncBedrock

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class TestSessions:
    parametrize = pytest.mark.parametrize("client", [False, True], indirect=True, ids=["loose", "strict"])

    @parametrize
    def test_method_create(self, client: Anthropic) -> None:
        session = Bedrock(client).sessions.create(
            agent="agent_011CZkYpogX7uDKUyvBTophP",
            environment_id="arn:aws:bedrock-agentcore:us-east-1:111122223333:runtime/example-sandbox-a1b2c3d4e5",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    def test_method_create_with_all_params(self, client: Anthropic) -> None:
        session = Bedrock(client).sessions.create(
            agent="agent_011CZkYpogX7uDKUyvBTophP",
            environment_id="arn:aws:bedrock-agentcore:us-east-1:111122223333:runtime/example-sandbox-a1b2c3d4e5",
            budget={
                "max_list_cost": {
                    "amount": "2500",
                    "currency": "USD",
                },
                "type": "limit",
            },
            execution_identity={
                "role_arn": "arn:aws:iam::111122223333:role/ExampleRole",
                "type": "aws_role",
            },
            initial_events=[
                {
                    "content": [
                        {
                            "text": "Summarize claim 2291.",
                            "type": "text",
                        }
                    ],
                    "type": "user.message",
                }
            ],
            metadata={"foo": "string"},
            resources=[
                {
                    "mount_as": "read_write",
                    "mount_path": "/mnt/outputs",
                    "region": "us-east-1",
                    "s3_uri": "s3://acme-agents/outputs/{session_id}/",
                    "type": "s3_mount",
                    "description": "The finished claim report",
                    "instructions": "Cite the file and page for every fact you take from these.",
                    "is_output": True,
                }
            ],
            role_arn="arn:y:iam::i:role/y",
            title="Claim 2291",
            working_directory="/",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    def test_raw_response_create(self, client: Anthropic) -> None:
        response = Bedrock(client).sessions.with_raw_response.create(
            agent="agent_011CZkYpogX7uDKUyvBTophP",
            environment_id="arn:aws:bedrock-agentcore:us-east-1:111122223333:runtime/example-sandbox-a1b2c3d4e5",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        session = response.parse()
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    def test_streaming_response_create(self, client: Anthropic) -> None:
        with Bedrock(client).sessions.with_streaming_response.create(
            agent="agent_011CZkYpogX7uDKUyvBTophP",
            environment_id="arn:aws:bedrock-agentcore:us-east-1:111122223333:runtime/example-sandbox-a1b2c3d4e5",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            session = response.parse()
            assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_method_retrieve(self, client: Anthropic) -> None:
        session = Bedrock(client).sessions.retrieve(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    def test_method_retrieve_with_all_params(self, client: Anthropic) -> None:
        session = Bedrock(client).sessions.retrieve(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    def test_raw_response_retrieve(self, client: Anthropic) -> None:
        response = Bedrock(client).sessions.with_raw_response.retrieve(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        session = response.parse()
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    def test_streaming_response_retrieve(self, client: Anthropic) -> None:
        with Bedrock(client).sessions.with_streaming_response.retrieve(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            session = response.parse()
            assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_retrieve(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `session_id` but received ''"):
            Bedrock(client).sessions.with_raw_response.retrieve(
                session_id="",
            )

    @parametrize
    def test_method_update(self, client: Anthropic) -> None:
        session = Bedrock(client).sessions.update(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    def test_method_update_with_all_params(self, client: Anthropic) -> None:
        session = Bedrock(client).sessions.update(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            agent={
                "mcp_servers": [
                    {
                        "gateway_arn": "arn:aws:bedrock-agentcore:us-east-1:111122223333:gateway/example-gateway-a1b2c3d4e5",
                        "name": "example-mcp",
                        "type": "aws_agentcore_gateway",
                    }
                ],
                "tools": [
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
            },
            budget={
                "max_list_cost": {
                    "amount": "2500",
                    "currency": "USD",
                },
                "type": "limit",
            },
            metadata={"foo": "string"},
            title="Claim 2291",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    def test_raw_response_update(self, client: Anthropic) -> None:
        response = Bedrock(client).sessions.with_raw_response.update(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        session = response.parse()
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    def test_streaming_response_update(self, client: Anthropic) -> None:
        with Bedrock(client).sessions.with_streaming_response.update(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            session = response.parse()
            assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_update(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `session_id` but received ''"):
            Bedrock(client).sessions.with_raw_response.update(
                session_id="",
            )

    @parametrize
    def test_method_list(self, client: Anthropic) -> None:
        session = Bedrock(client).sessions.list(
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(
            SyncBidirectionalPageCursor[BetaManagedAgentsBedrockSessionListItem], session, path=["response"]
        )

    @parametrize
    def test_method_list_with_all_params(self, client: Anthropic) -> None:
        session = Bedrock(client).sessions.list(
            agent_id="agent_id",
            agent_version=0,
            created_at_gt=parse_datetime("2019-12-27T18:11:19.117Z"),
            created_at_gte=parse_datetime("2019-12-27T18:11:19.117Z"),
            created_at_lt=parse_datetime("2019-12-27T18:11:19.117Z"),
            created_at_lte=parse_datetime("2019-12-27T18:11:19.117Z"),
            created_by_me=True,
            include_archived=True,
            limit=0,
            memory_store_id="memory_store_id",
            order="asc",
            page="page",
            statuses=["rescheduling"],
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(
            SyncBidirectionalPageCursor[BetaManagedAgentsBedrockSessionListItem], session, path=["response"]
        )

    @parametrize
    def test_raw_response_list(self, client: Anthropic) -> None:
        response = Bedrock(client).sessions.with_raw_response.list(
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        session = response.parse()
        assert_matches_type(
            SyncBidirectionalPageCursor[BetaManagedAgentsBedrockSessionListItem], session, path=["response"]
        )

    @parametrize
    def test_streaming_response_list(self, client: Anthropic) -> None:
        with Bedrock(client).sessions.with_streaming_response.list(
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            session = response.parse()
            assert_matches_type(
                SyncBidirectionalPageCursor[BetaManagedAgentsBedrockSessionListItem], session, path=["response"]
            )

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_method_delete(self, client: Anthropic) -> None:
        session = Bedrock(client).sessions.delete(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsDeletedSession, session, path=["response"])

    @parametrize
    def test_method_delete_with_all_params(self, client: Anthropic) -> None:
        session = Bedrock(client).sessions.delete(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsDeletedSession, session, path=["response"])

    @parametrize
    def test_raw_response_delete(self, client: Anthropic) -> None:
        response = Bedrock(client).sessions.with_raw_response.delete(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        session = response.parse()
        assert_matches_type(BetaManagedAgentsDeletedSession, session, path=["response"])

    @parametrize
    def test_streaming_response_delete(self, client: Anthropic) -> None:
        with Bedrock(client).sessions.with_streaming_response.delete(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            session = response.parse()
            assert_matches_type(BetaManagedAgentsDeletedSession, session, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_delete(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `session_id` but received ''"):
            Bedrock(client).sessions.with_raw_response.delete(
                session_id="",
            )

    @parametrize
    def test_method_archive(self, client: Anthropic) -> None:
        session = Bedrock(client).sessions.archive(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    def test_method_archive_with_all_params(self, client: Anthropic) -> None:
        session = Bedrock(client).sessions.archive(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    def test_raw_response_archive(self, client: Anthropic) -> None:
        response = Bedrock(client).sessions.with_raw_response.archive(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        session = response.parse()
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    def test_streaming_response_archive(self, client: Anthropic) -> None:
        with Bedrock(client).sessions.with_streaming_response.archive(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            session = response.parse()
            assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_archive(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `session_id` but received ''"):
            Bedrock(client).sessions.with_raw_response.archive(
                session_id="",
            )


class TestAsyncSessions:
    parametrize = pytest.mark.parametrize(
        "async_client", [False, True, {"http_client": "aiohttp"}], indirect=True, ids=["loose", "strict", "aiohttp"]
    )

    @parametrize
    async def test_method_create(self, async_client: AsyncAnthropic) -> None:
        session = await AsyncBedrock(async_client).sessions.create(
            agent="agent_011CZkYpogX7uDKUyvBTophP",
            environment_id="arn:aws:bedrock-agentcore:us-east-1:111122223333:runtime/example-sandbox-a1b2c3d4e5",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    async def test_method_create_with_all_params(self, async_client: AsyncAnthropic) -> None:
        session = await AsyncBedrock(async_client).sessions.create(
            agent="agent_011CZkYpogX7uDKUyvBTophP",
            environment_id="arn:aws:bedrock-agentcore:us-east-1:111122223333:runtime/example-sandbox-a1b2c3d4e5",
            budget={
                "max_list_cost": {
                    "amount": "2500",
                    "currency": "USD",
                },
                "type": "limit",
            },
            execution_identity={
                "role_arn": "arn:aws:iam::111122223333:role/ExampleRole",
                "type": "aws_role",
            },
            initial_events=[
                {
                    "content": [
                        {
                            "text": "Summarize claim 2291.",
                            "type": "text",
                        }
                    ],
                    "type": "user.message",
                }
            ],
            metadata={"foo": "string"},
            resources=[
                {
                    "mount_as": "read_write",
                    "mount_path": "/mnt/outputs",
                    "region": "us-east-1",
                    "s3_uri": "s3://acme-agents/outputs/{session_id}/",
                    "type": "s3_mount",
                    "description": "The finished claim report",
                    "instructions": "Cite the file and page for every fact you take from these.",
                    "is_output": True,
                }
            ],
            role_arn="arn:y:iam::i:role/y",
            title="Claim 2291",
            working_directory="/",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    async def test_raw_response_create(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).sessions.with_raw_response.create(
            agent="agent_011CZkYpogX7uDKUyvBTophP",
            environment_id="arn:aws:bedrock-agentcore:us-east-1:111122223333:runtime/example-sandbox-a1b2c3d4e5",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        session = await response.parse()
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    async def test_streaming_response_create(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).sessions.with_streaming_response.create(
            agent="agent_011CZkYpogX7uDKUyvBTophP",
            environment_id="arn:aws:bedrock-agentcore:us-east-1:111122223333:runtime/example-sandbox-a1b2c3d4e5",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            session = await response.parse()
            assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_method_retrieve(self, async_client: AsyncAnthropic) -> None:
        session = await AsyncBedrock(async_client).sessions.retrieve(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    async def test_method_retrieve_with_all_params(self, async_client: AsyncAnthropic) -> None:
        session = await AsyncBedrock(async_client).sessions.retrieve(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    async def test_raw_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).sessions.with_raw_response.retrieve(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        session = await response.parse()
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    async def test_streaming_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).sessions.with_streaming_response.retrieve(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            session = await response.parse()
            assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_retrieve(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `session_id` but received ''"):
            await AsyncBedrock(async_client).sessions.with_raw_response.retrieve(
                session_id="",
            )

    @parametrize
    async def test_method_update(self, async_client: AsyncAnthropic) -> None:
        session = await AsyncBedrock(async_client).sessions.update(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    async def test_method_update_with_all_params(self, async_client: AsyncAnthropic) -> None:
        session = await AsyncBedrock(async_client).sessions.update(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            agent={
                "mcp_servers": [
                    {
                        "gateway_arn": "arn:aws:bedrock-agentcore:us-east-1:111122223333:gateway/example-gateway-a1b2c3d4e5",
                        "name": "example-mcp",
                        "type": "aws_agentcore_gateway",
                    }
                ],
                "tools": [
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
            },
            budget={
                "max_list_cost": {
                    "amount": "2500",
                    "currency": "USD",
                },
                "type": "limit",
            },
            metadata={"foo": "string"},
            title="Claim 2291",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    async def test_raw_response_update(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).sessions.with_raw_response.update(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        session = await response.parse()
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    async def test_streaming_response_update(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).sessions.with_streaming_response.update(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            session = await response.parse()
            assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_update(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `session_id` but received ''"):
            await AsyncBedrock(async_client).sessions.with_raw_response.update(
                session_id="",
            )

    @parametrize
    async def test_method_list(self, async_client: AsyncAnthropic) -> None:
        session = await AsyncBedrock(async_client).sessions.list(
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(
            AsyncBidirectionalPageCursor[BetaManagedAgentsBedrockSessionListItem], session, path=["response"]
        )

    @parametrize
    async def test_method_list_with_all_params(self, async_client: AsyncAnthropic) -> None:
        session = await AsyncBedrock(async_client).sessions.list(
            agent_id="agent_id",
            agent_version=0,
            created_at_gt=parse_datetime("2019-12-27T18:11:19.117Z"),
            created_at_gte=parse_datetime("2019-12-27T18:11:19.117Z"),
            created_at_lt=parse_datetime("2019-12-27T18:11:19.117Z"),
            created_at_lte=parse_datetime("2019-12-27T18:11:19.117Z"),
            created_by_me=True,
            include_archived=True,
            limit=0,
            memory_store_id="memory_store_id",
            order="asc",
            page="page",
            statuses=["rescheduling"],
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(
            AsyncBidirectionalPageCursor[BetaManagedAgentsBedrockSessionListItem], session, path=["response"]
        )

    @parametrize
    async def test_raw_response_list(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).sessions.with_raw_response.list(
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        session = await response.parse()
        assert_matches_type(
            AsyncBidirectionalPageCursor[BetaManagedAgentsBedrockSessionListItem], session, path=["response"]
        )

    @parametrize
    async def test_streaming_response_list(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).sessions.with_streaming_response.list(
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            session = await response.parse()
            assert_matches_type(
                AsyncBidirectionalPageCursor[BetaManagedAgentsBedrockSessionListItem], session, path=["response"]
            )

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_method_delete(self, async_client: AsyncAnthropic) -> None:
        session = await AsyncBedrock(async_client).sessions.delete(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsDeletedSession, session, path=["response"])

    @parametrize
    async def test_method_delete_with_all_params(self, async_client: AsyncAnthropic) -> None:
        session = await AsyncBedrock(async_client).sessions.delete(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsDeletedSession, session, path=["response"])

    @parametrize
    async def test_raw_response_delete(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).sessions.with_raw_response.delete(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        session = await response.parse()
        assert_matches_type(BetaManagedAgentsDeletedSession, session, path=["response"])

    @parametrize
    async def test_streaming_response_delete(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).sessions.with_streaming_response.delete(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            session = await response.parse()
            assert_matches_type(BetaManagedAgentsDeletedSession, session, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_delete(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `session_id` but received ''"):
            await AsyncBedrock(async_client).sessions.with_raw_response.delete(
                session_id="",
            )

    @parametrize
    async def test_method_archive(self, async_client: AsyncAnthropic) -> None:
        session = await AsyncBedrock(async_client).sessions.archive(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    async def test_method_archive_with_all_params(self, async_client: AsyncAnthropic) -> None:
        session = await AsyncBedrock(async_client).sessions.archive(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    async def test_raw_response_archive(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).sessions.with_raw_response.archive(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        session = await response.parse()
        assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

    @parametrize
    async def test_streaming_response_archive(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).sessions.with_streaming_response.archive(
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            session = await response.parse()
            assert_matches_type(BetaManagedAgentsBedrockSession, session, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_archive(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `session_id` but received ''"):
            await AsyncBedrock(async_client).sessions.with_raw_response.archive(
                session_id="",
            )
