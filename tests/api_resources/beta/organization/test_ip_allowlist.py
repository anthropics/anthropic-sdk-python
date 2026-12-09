from __future__ import annotations

import os
from typing import Any, cast

import pytest

from anthropic import Anthropic, AsyncAnthropic
from tests.utils import assert_matches_type
from anthropic.types.beta.organization import BetaIPAllowlist

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class TestIPAllowlist:
    parametrize = pytest.mark.parametrize("client", [False, True], indirect=True, ids=["loose", "strict"])

    @parametrize
    def test_method_retrieve(self, client: Anthropic) -> None:
        ip_allowlist = client.beta.organization.ip_allowlist.retrieve(
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaIPAllowlist, ip_allowlist, path=["response"])

    @parametrize
    def test_method_retrieve_with_all_params(self, client: Anthropic) -> None:
        ip_allowlist = client.beta.organization.ip_allowlist.retrieve(
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaIPAllowlist, ip_allowlist, path=["response"])

    @parametrize
    def test_raw_response_retrieve(self, client: Anthropic) -> None:
        response = client.beta.organization.ip_allowlist.with_raw_response.retrieve(
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        ip_allowlist = response.parse()
        assert_matches_type(BetaIPAllowlist, ip_allowlist, path=["response"])

    @parametrize
    def test_streaming_response_retrieve(self, client: Anthropic) -> None:
        with client.beta.organization.ip_allowlist.with_streaming_response.retrieve(
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            ip_allowlist = response.parse()
            assert_matches_type(BetaIPAllowlist, ip_allowlist, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_method_update(self, client: Anthropic) -> None:
        ip_allowlist = client.beta.organization.ip_allowlist.update(
            ip_ranges=["192.0.2.0/24", "2001:db8::/48"],
            ip_ranges_version="308c1d686d21b8f5ba8ad995ce27a5c68ffb2278b0979e6446406b4fdb02a5ae",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaIPAllowlist, ip_allowlist, path=["response"])

    @parametrize
    def test_method_update_with_all_params(self, client: Anthropic) -> None:
        ip_allowlist = client.beta.organization.ip_allowlist.update(
            ip_ranges=["192.0.2.0/24", "2001:db8::/48"],
            ip_ranges_version="308c1d686d21b8f5ba8ad995ce27a5c68ffb2278b0979e6446406b4fdb02a5ae",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaIPAllowlist, ip_allowlist, path=["response"])

    @parametrize
    def test_raw_response_update(self, client: Anthropic) -> None:
        response = client.beta.organization.ip_allowlist.with_raw_response.update(
            ip_ranges=["192.0.2.0/24", "2001:db8::/48"],
            ip_ranges_version="308c1d686d21b8f5ba8ad995ce27a5c68ffb2278b0979e6446406b4fdb02a5ae",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        ip_allowlist = response.parse()
        assert_matches_type(BetaIPAllowlist, ip_allowlist, path=["response"])

    @parametrize
    def test_streaming_response_update(self, client: Anthropic) -> None:
        with client.beta.organization.ip_allowlist.with_streaming_response.update(
            ip_ranges=["192.0.2.0/24", "2001:db8::/48"],
            ip_ranges_version="308c1d686d21b8f5ba8ad995ce27a5c68ffb2278b0979e6446406b4fdb02a5ae",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            ip_allowlist = response.parse()
            assert_matches_type(BetaIPAllowlist, ip_allowlist, path=["response"])

        assert cast(Any, response.is_closed) is True


class TestAsyncIPAllowlist:
    parametrize = pytest.mark.parametrize(
        "async_client", [False, True, {"http_client": "aiohttp"}], indirect=True, ids=["loose", "strict", "aiohttp"]
    )

    @parametrize
    async def test_method_retrieve(self, async_client: AsyncAnthropic) -> None:
        ip_allowlist = await async_client.beta.organization.ip_allowlist.retrieve(
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaIPAllowlist, ip_allowlist, path=["response"])

    @parametrize
    async def test_method_retrieve_with_all_params(self, async_client: AsyncAnthropic) -> None:
        ip_allowlist = await async_client.beta.organization.ip_allowlist.retrieve(
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaIPAllowlist, ip_allowlist, path=["response"])

    @parametrize
    async def test_raw_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.ip_allowlist.with_raw_response.retrieve(
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        ip_allowlist = await response.parse()
        assert_matches_type(BetaIPAllowlist, ip_allowlist, path=["response"])

    @parametrize
    async def test_streaming_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.ip_allowlist.with_streaming_response.retrieve(
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            ip_allowlist = await response.parse()
            assert_matches_type(BetaIPAllowlist, ip_allowlist, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_method_update(self, async_client: AsyncAnthropic) -> None:
        ip_allowlist = await async_client.beta.organization.ip_allowlist.update(
            ip_ranges=["192.0.2.0/24", "2001:db8::/48"],
            ip_ranges_version="308c1d686d21b8f5ba8ad995ce27a5c68ffb2278b0979e6446406b4fdb02a5ae",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaIPAllowlist, ip_allowlist, path=["response"])

    @parametrize
    async def test_method_update_with_all_params(self, async_client: AsyncAnthropic) -> None:
        ip_allowlist = await async_client.beta.organization.ip_allowlist.update(
            ip_ranges=["192.0.2.0/24", "2001:db8::/48"],
            ip_ranges_version="308c1d686d21b8f5ba8ad995ce27a5c68ffb2278b0979e6446406b4fdb02a5ae",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaIPAllowlist, ip_allowlist, path=["response"])

    @parametrize
    async def test_raw_response_update(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.ip_allowlist.with_raw_response.update(
            ip_ranges=["192.0.2.0/24", "2001:db8::/48"],
            ip_ranges_version="308c1d686d21b8f5ba8ad995ce27a5c68ffb2278b0979e6446406b4fdb02a5ae",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        ip_allowlist = await response.parse()
        assert_matches_type(BetaIPAllowlist, ip_allowlist, path=["response"])

    @parametrize
    async def test_streaming_response_update(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.ip_allowlist.with_streaming_response.update(
            ip_ranges=["192.0.2.0/24", "2001:db8::/48"],
            ip_ranges_version="308c1d686d21b8f5ba8ad995ce27a5c68ffb2278b0979e6446406b4fdb02a5ae",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            ip_allowlist = await response.parse()
            assert_matches_type(BetaIPAllowlist, ip_allowlist, path=["response"])

        assert cast(Any, response.is_closed) is True
