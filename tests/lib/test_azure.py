from __future__ import annotations

from typing import cast
from typing_extensions import Protocol

import httpx2
import pytest
from respx import MockRouter

from anthropic._cloud_clients.foundry import AnthropicFoundry, AsyncAnthropicFoundry


class MockRequestCall(Protocol):
    request: httpx2.Request


class TestAnthropicFoundry:
    def test_copy_x_stainless_helper_header_appends(self) -> None:
        """x-stainless-helper accumulates across copies instead of being clobbered."""
        client = AnthropicFoundry(
            api_key="test-key",
            resource="example-resource",
            default_headers={"x-stainless-helper": "parent"},
        )

        copied = client.with_options(default_headers={"x-stainless-helper": "child"})
        assert copied.default_headers.get("x-stainless-helper") == "parent, child"


class TestAsyncAnthropicFoundry:
    def test_copy_x_stainless_helper_header_appends(self) -> None:
        """x-stainless-helper accumulates across copies instead of being clobbered."""
        client = AsyncAnthropicFoundry(
            api_key="test-key",
            resource="example-resource",
            default_headers={"x-stainless-helper": "parent"},
        )

        copied = client.with_options(default_headers={"x-stainless-helper": "child"})
        assert copied.default_headers.get("x-stainless-helper") == "parent, child"


class TestFoundryUserProfiles:
    @pytest.mark.respx()
    @pytest.mark.asyncio
    @pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
    async def test_user_profile_id_header(self, sync: bool, respx_mock: MockRouter) -> None:
        respx_mock.post("https://example-resource.services.ai.azure.com/anthropic/v1/messages").mock(
            return_value=httpx2.Response(200, json={"foo": "bar"})
        )
        client_headers = {"anthropic-user-profile-id": "uprof_client"}

        if sync:
            client = AnthropicFoundry(
                api_key="foundry-key", resource="example-resource", default_headers=client_headers
            )
            client.messages.create(
                max_tokens=16,
                messages=[{"role": "user", "content": "Hello"}],
                model="claude",
                user_profile_id="uprof_test",
            )
            client.messages.create(max_tokens=16, messages=[{"role": "user", "content": "Hello"}], model="claude")
        else:
            async_client = AsyncAnthropicFoundry(
                api_key="foundry-key", resource="example-resource", default_headers=client_headers
            )
            await async_client.messages.create(
                max_tokens=16,
                messages=[{"role": "user", "content": "Hello"}],
                model="claude",
                user_profile_id="uprof_test",
            )
            await async_client.messages.create(
                max_tokens=16, messages=[{"role": "user", "content": "Hello"}], model="claude"
            )

        requests = [call.request for call in cast("list[MockRequestCall]", respx_mock.calls)]
        assert [request.headers["anthropic-user-profile-id"] for request in requests] == ["uprof_test", "uprof_client"]
