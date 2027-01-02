from __future__ import annotations

import os
from typing import Any, cast

import pytest

from anthropic import Anthropic, AsyncAnthropic
from tests.utils import assert_matches_type
from anthropic.pagination import SyncPageCursor, AsyncPageCursor
from anthropic.types.beta.organization.apps import BetaProjectTagKey

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class TestProjectTagKeys:
    parametrize = pytest.mark.parametrize("client", [False, True], indirect=True, ids=["loose", "strict"])

    @parametrize
    def test_method_retrieve(self, client: Anthropic) -> None:
        project_tag_key = client.beta.organization.apps.project_tag_keys.retrieve(
            project_tag_key_id="project_tag_key_id",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaProjectTagKey, project_tag_key, path=["response"])

    @parametrize
    def test_method_retrieve_with_all_params(self, client: Anthropic) -> None:
        project_tag_key = client.beta.organization.apps.project_tag_keys.retrieve(
            project_tag_key_id="project_tag_key_id",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaProjectTagKey, project_tag_key, path=["response"])

    @parametrize
    def test_raw_response_retrieve(self, client: Anthropic) -> None:
        response = client.beta.organization.apps.project_tag_keys.with_raw_response.retrieve(
            project_tag_key_id="project_tag_key_id",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        project_tag_key = response.parse()
        assert_matches_type(BetaProjectTagKey, project_tag_key, path=["response"])

    @parametrize
    def test_streaming_response_retrieve(self, client: Anthropic) -> None:
        with client.beta.organization.apps.project_tag_keys.with_streaming_response.retrieve(
            project_tag_key_id="project_tag_key_id",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            project_tag_key = response.parse()
            assert_matches_type(BetaProjectTagKey, project_tag_key, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_retrieve(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `project_tag_key_id` but received ''"):
            client.beta.organization.apps.project_tag_keys.with_raw_response.retrieve(
                project_tag_key_id="",
            )

    @parametrize
    def test_method_list(self, client: Anthropic) -> None:
        project_tag_key = client.beta.organization.apps.project_tag_keys.list(
            extra_query={"beta": "true"},
        )
        assert_matches_type(SyncPageCursor[BetaProjectTagKey], project_tag_key, path=["response"])

    @parametrize
    def test_method_list_with_all_params(self, client: Anthropic) -> None:
        project_tag_key = client.beta.organization.apps.project_tag_keys.list(
            include_archived=True,
            limit=1,
            page="page",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(SyncPageCursor[BetaProjectTagKey], project_tag_key, path=["response"])

    @parametrize
    def test_raw_response_list(self, client: Anthropic) -> None:
        response = client.beta.organization.apps.project_tag_keys.with_raw_response.list(
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        project_tag_key = response.parse()
        assert_matches_type(SyncPageCursor[BetaProjectTagKey], project_tag_key, path=["response"])

    @parametrize
    def test_streaming_response_list(self, client: Anthropic) -> None:
        with client.beta.organization.apps.project_tag_keys.with_streaming_response.list(
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            project_tag_key = response.parse()
            assert_matches_type(SyncPageCursor[BetaProjectTagKey], project_tag_key, path=["response"])

        assert cast(Any, response.is_closed) is True


class TestAsyncProjectTagKeys:
    parametrize = pytest.mark.parametrize(
        "async_client", [False, True, {"http_client": "aiohttp"}], indirect=True, ids=["loose", "strict", "aiohttp"]
    )

    @parametrize
    async def test_method_retrieve(self, async_client: AsyncAnthropic) -> None:
        project_tag_key = await async_client.beta.organization.apps.project_tag_keys.retrieve(
            project_tag_key_id="project_tag_key_id",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaProjectTagKey, project_tag_key, path=["response"])

    @parametrize
    async def test_method_retrieve_with_all_params(self, async_client: AsyncAnthropic) -> None:
        project_tag_key = await async_client.beta.organization.apps.project_tag_keys.retrieve(
            project_tag_key_id="project_tag_key_id",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaProjectTagKey, project_tag_key, path=["response"])

    @parametrize
    async def test_raw_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.apps.project_tag_keys.with_raw_response.retrieve(
            project_tag_key_id="project_tag_key_id",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        project_tag_key = await response.parse()
        assert_matches_type(BetaProjectTagKey, project_tag_key, path=["response"])

    @parametrize
    async def test_streaming_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.apps.project_tag_keys.with_streaming_response.retrieve(
            project_tag_key_id="project_tag_key_id",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            project_tag_key = await response.parse()
            assert_matches_type(BetaProjectTagKey, project_tag_key, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_retrieve(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `project_tag_key_id` but received ''"):
            await async_client.beta.organization.apps.project_tag_keys.with_raw_response.retrieve(
                project_tag_key_id="",
            )

    @parametrize
    async def test_method_list(self, async_client: AsyncAnthropic) -> None:
        project_tag_key = await async_client.beta.organization.apps.project_tag_keys.list(
            extra_query={"beta": "true"},
        )
        assert_matches_type(AsyncPageCursor[BetaProjectTagKey], project_tag_key, path=["response"])

    @parametrize
    async def test_method_list_with_all_params(self, async_client: AsyncAnthropic) -> None:
        project_tag_key = await async_client.beta.organization.apps.project_tag_keys.list(
            include_archived=True,
            limit=1,
            page="page",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(AsyncPageCursor[BetaProjectTagKey], project_tag_key, path=["response"])

    @parametrize
    async def test_raw_response_list(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.apps.project_tag_keys.with_raw_response.list(
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        project_tag_key = await response.parse()
        assert_matches_type(AsyncPageCursor[BetaProjectTagKey], project_tag_key, path=["response"])

    @parametrize
    async def test_streaming_response_list(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.apps.project_tag_keys.with_streaming_response.list(
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            project_tag_key = await response.parse()
            assert_matches_type(AsyncPageCursor[BetaProjectTagKey], project_tag_key, path=["response"])

        assert cast(Any, response.is_closed) is True
