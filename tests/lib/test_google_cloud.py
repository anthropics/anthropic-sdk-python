from __future__ import annotations

import re
import json
import pathlib
from typing import Any, cast

import httpx2
import pytest
from respx import MockRouter

from anthropic._cloud_clients.google_cloud import (
    AnthropicGoogleCloud,
    AsyncAnthropicGoogleCloud,
)


@pytest.fixture(autouse=True)
def _isolate_environment(monkeypatch: pytest.MonkeyPatch) -> None:  # pyright: ignore[reportUnusedFunction]
    """Ambient first-party / google-cloud env vars must not leak into these tests."""
    for name in (
        "ANTHROPIC_GOOGLE_CLOUD_PROJECT",
        "ANTHROPIC_GOOGLE_CLOUD_LOCATION",
        "ANTHROPIC_GOOGLE_CLOUD_WORKSPACE_ID",
        "ANTHROPIC_GOOGLE_CLOUD_BASE_URL",
        "GOOGLE_CLOUD_PROJECT",
        "ANTHROPIC_API_KEY",
        "ANTHROPIC_AUTH_TOKEN",
        "ANTHROPIC_BASE_URL",
        "ANTHROPIC_CUSTOM_HEADERS",
        "ANTHROPIC_WEBHOOK_SIGNING_KEY",
        "ANTHROPIC_CONFIG_DIR",
        "ANTHROPIC_PROFILE",
    ):
        monkeypatch.delenv(name, raising=False)


class _FakeCredentials:
    """Duck-typed stand-in for a `google.auth` Credentials object."""

    def __init__(self, token: str | None, *, expired: bool = False, project_id: str | None = None) -> None:
        self.token = token
        self.expired = expired
        self.project_id = project_id
        self.refresh_calls = 0

    def refresh(self, _request: object) -> None:
        self.refresh_calls += 1
        self.token = "refreshed-token"
        self.expired = False


class TestAnthropicGoogleCloud:
    def test_google_credentials_exposed_without_shadowing_base_attribute(self) -> None:
        creds = _FakeCredentials(token="tok")
        client = AnthropicGoogleCloud(
            base_url="https://example.test/", workspace_id="wrkspc_x", credentials=cast(Any, creds)
        )
        assert client.google_credentials is creds
        # `.credentials` is the base client's first-party provider slot — never the
        # Google credentials, and never engaged on this client.
        assert client.credentials is None

    def test_no_spurious_env_shadow_warning(
        self, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
    ) -> None:
        # The base client's "unset ANTHROPIC_API_KEY" credential-precedence warning
        # is about its auto-discovery chain, which never engages for this subclass.
        monkeypatch.setattr("anthropic.lib.credentials._auth._warn_once_seen", set[str]())
        monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-x")
        monkeypatch.setenv("ANTHROPIC_PROFILE", "dev")
        AnthropicGoogleCloud(base_url="https://example.test/", workspace_id="wrkspc_x", token_provider=lambda: "tok")
        assert [r.getMessage() for r in caplog.records if r.name == "anthropic.lib.credentials._auth"] == []


@pytest.mark.respx()
def test_client_identity_headers_are_kept(respx_mock: MockRouter) -> None:
    respx_mock.post(re.compile(r"https://example\.test/.*")).mock(
        return_value=httpx2.Response(200, json={"foo": "bar"})
    )
    client = AnthropicGoogleCloud(
        base_url="https://example.test/",
        workspace_id="wrkspc_x",
        token_provider=lambda: "gcp-token",
        default_headers={"anthropic-user-profile-id": "uprof_client", "anthropic-workspace-id": "wrkspc_client"},
    )

    client.messages.create(max_tokens=16, messages=[{"role": "user", "content": "hi"}], model="claude-haiku-4-5")
    client.messages.create(
        max_tokens=16,
        messages=[{"role": "user", "content": "hi"}],
        model="claude-haiku-4-5",
        user_profile_id="uprof_request",
        workspace_id="wrkspc_request",
    )

    calls = cast("list[Any]", respx_mock.calls)
    assert len(calls) == 2
    assert calls[0].request.headers["anthropic-user-profile-id"] == "uprof_client"
    assert calls[0].request.headers["anthropic-workspace-id"] == "wrkspc_client"
    assert calls[1].request.headers["anthropic-user-profile-id"] == "uprof_request"
    assert calls[1].request.headers["anthropic-workspace-id"] == "wrkspc_request"


@pytest.mark.respx()
async def test_client_identity_headers_are_kept_async(respx_mock: MockRouter) -> None:
    respx_mock.post(re.compile(r"https://example\.test/.*")).mock(
        return_value=httpx2.Response(200, json={"foo": "bar"})
    )
    client = AsyncAnthropicGoogleCloud(
        base_url="https://example.test/",
        workspace_id="wrkspc_x",
        token_provider=lambda: "gcp-token",
        default_headers={"anthropic-user-profile-id": "uprof_client", "anthropic-workspace-id": "wrkspc_client"},
    )

    await client.messages.create(max_tokens=16, messages=[{"role": "user", "content": "hi"}], model="claude-haiku-4-5")
    await client.messages.create(
        max_tokens=16,
        messages=[{"role": "user", "content": "hi"}],
        model="claude-haiku-4-5",
        user_profile_id="uprof_request",
        workspace_id="wrkspc_request",
    )

    calls = cast("list[Any]", respx_mock.calls)
    assert len(calls) == 2
    assert calls[0].request.headers["anthropic-user-profile-id"] == "uprof_client"
    assert calls[0].request.headers["anthropic-workspace-id"] == "wrkspc_client"
    assert calls[1].request.headers["anthropic-user-profile-id"] == "uprof_request"
    assert calls[1].request.headers["anthropic-workspace-id"] == "wrkspc_request"


def _assert_credential_chain_off(client: AnthropicGoogleCloud | AsyncAnthropicGoogleCloud) -> None:
    from anthropic._client import _is_base_client

    assert _is_base_client(client) is False
    assert client.credentials is None
    assert client.api_key is None
    assert client.auth_token is None


def test_base_credential_chain_never_engages(monkeypatch: pytest.MonkeyPatch) -> None:
    # The base client's credential auto-discovery (profiles / workload identity /
    # token cache) is gated on `_is_base_client()`; pin that it never runs for
    # this subclass even when no other credential source is configured.
    def _fail(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("base credential-discovery chain must not engage for AnthropicGoogleCloud")

    monkeypatch.setattr("anthropic._client.default_credentials", _fail)

    client = AnthropicGoogleCloud(
        base_url="https://example.test/", workspace_id="wrkspc_x", token_provider=lambda: "tok"
    )
    _assert_credential_chain_off(client)


async def test_base_credential_chain_never_engages_async(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fail(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("base credential-discovery chain must not engage for AsyncAnthropicGoogleCloud")

    monkeypatch.setattr("anthropic._client.default_credentials", _fail)

    client = AsyncAnthropicGoogleCloud(
        base_url="https://example.test/", workspace_id="wrkspc_x", token_provider=lambda: "tok"
    )
    _assert_credential_chain_off(client)


@pytest.fixture
def profile_config_dir(tmp_path: pathlib.Path) -> pathlib.Path:
    """A fully-resolvable Anthropic profile (config + oauth credentials + base_url)
    that the base client's credential chain would adopt if it ever ran."""
    (tmp_path / "configs").mkdir()
    (tmp_path / "credentials").mkdir()
    (tmp_path / "configs" / "default.json").write_text(
        json.dumps(
            {
                "version": "1.0",
                "organization_id": "org_profile_should_not_leak",
                "base_url": "https://profile-gateway.example.com",
                "authentication": {"type": "user_oauth"},
            }
        )
    )
    (tmp_path / "credentials" / "default.json").write_text(
        json.dumps(
            {
                "version": "1.0",
                "type": "oauth_token",
                "access_token": "profile-oauth-token-should-not-leak",
                "refresh_token": "profile-refresh-token",
                "expires_at": 4102444800000,
            }
        )
    )
    return tmp_path


@pytest.mark.respx()
def test_resolvable_profile_cannot_leak(
    respx_mock: MockRouter, monkeypatch: pytest.MonkeyPatch, profile_config_dir: pathlib.Path
) -> None:
    # An ANTHROPIC_PROFILE / ANTHROPIC_CONFIG_DIR pointing at a real on-disk profile
    # must not be able to attach its base_url or oauth token to this client's requests.
    monkeypatch.setenv("ANTHROPIC_CONFIG_DIR", str(profile_config_dir))
    monkeypatch.setenv("ANTHROPIC_PROFILE", "default")
    respx_mock.post(re.compile(r"https://claude\.googleapis\.com/.*")).mock(
        return_value=httpx2.Response(200, json={"foo": "bar"})
    )

    client = AnthropicGoogleCloud(
        project="my-project", location="us-central1", workspace_id="wrkspc_x", token_provider=lambda: "gcp-token"
    )
    _assert_credential_chain_off(client)
    client.messages.create(max_tokens=16, messages=[{"role": "user", "content": "hi"}], model="claude-haiku-4-5")

    calls = cast("list[Any]", respx_mock.calls)
    req = calls[0].request
    assert req.url.host == "claude.googleapis.com"
    assert "profile-gateway.example.com" not in str(req.url)
    assert req.headers.get_list("authorization") == ["Bearer gcp-token"]
    assert "profile-oauth-token-should-not-leak" not in repr(req.headers)


@pytest.mark.respx()
async def test_resolvable_profile_cannot_leak_async(
    respx_mock: MockRouter, monkeypatch: pytest.MonkeyPatch, profile_config_dir: pathlib.Path
) -> None:
    monkeypatch.setenv("ANTHROPIC_CONFIG_DIR", str(profile_config_dir))
    monkeypatch.setenv("ANTHROPIC_PROFILE", "default")
    respx_mock.post(re.compile(r"https://example\.test/.*")).mock(
        return_value=httpx2.Response(200, json={"foo": "bar"})
    )

    client = AsyncAnthropicGoogleCloud(
        base_url="https://example.test/", workspace_id="wrkspc_x", token_provider=lambda: "gcp-token"
    )
    _assert_credential_chain_off(client)
    await client.messages.create(max_tokens=16, messages=[{"role": "user", "content": "hi"}], model="claude-haiku-4-5")

    calls = cast("list[Any]", respx_mock.calls)
    req = calls[0].request
    assert req.headers.get_list("authorization") == ["Bearer gcp-token"]
    assert "profile-oauth-token-should-not-leak" not in repr(req.headers)


_WORKSPACE_LIST: dict[str, object] = {"data": [], "has_more": False, "first_id": None, "last_id": None}
