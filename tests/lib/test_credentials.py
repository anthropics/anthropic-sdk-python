from __future__ import annotations

import os
import sys
import copy
import json
import time
import asyncio
import logging
import pathlib
import functools
import itertools
import threading
from types import SimpleNamespace
from typing import Any, Dict, List, Callable, Optional, NamedTuple, cast
from unittest.mock import MagicMock
from typing_extensions import Protocol, override

import httpx2
import pytest
import time_machine
from respx import MockRouter

import anthropic
from anthropic import (
    CallNext,
    EnvToken,
    Anthropic,
    APIRequest,
    TokenCache,
    AccessToken,
    APIResponse,
    StaticToken,
    AsyncCallNext,
    AnthropicError,
    AsyncAnthropic,
    InMemoryConfig,
    CredentialsFile,
    AsyncAPIResponse,
    CredentialsError,
    IdentityTokenFile,
    APIConnectionError,
    WorkloadIdentityError,
    IdentityTokenFileError,
    WorkloadIdentityCredentials,
    default_credentials,
    exchange_federation_assertion,
)
from anthropic._version import __version__
from anthropic._base_client import BaseClient, FinalRequestOptions
from anthropic.lib.credentials import BaseURLBoundProvider
from anthropic.lib.credentials._types import is_async_token_provider
from anthropic.lib.credentials._constants import (
    TOKEN_ENDPOINT,
    GRANT_TYPE_JWT_BEARER,
    OAUTH_API_BETA_HEADER,
    FEDERATION_BETA_HEADER,
)

from .utils import low_retry_timeout

BASE_URL = "https://api.anthropic.com"
TOKEN_URL = f"{BASE_URL}{TOKEN_ENDPOINT}"
# A second deployment, for tests that build clients against two hosts at once.
OTHER_BASE_URL = "https://api.other.example"
OTHER_TOKEN_URL = f"{OTHER_BASE_URL}{TOKEN_ENDPOINT}"

_ALL_ENV = [
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_AUTH_TOKEN",
    "ANTHROPIC_CONFIG_DIR",
    "ANTHROPIC_PROFILE",
    "ANTHROPIC_IDENTITY_TOKEN",
    "ANTHROPIC_IDENTITY_TOKEN_FILE",
    "ANTHROPIC_FEDERATION_RULE_ID",
    "ANTHROPIC_ORGANIZATION_ID",
    "ANTHROPIC_SERVICE_ACCOUNT_ID",
    "ANTHROPIC_WORKSPACE_ID",
    "ANTHROPIC_SCOPE",
]

_CREDENTIAL_ARGUMENTS = ["api_key", "auth_token", "credentials", "config", "profile"]

_BOTH_STATIC_ENV_VARS_WARNING = (
    "Anthropic: ANTHROPIC_API_KEY and ANTHROPIC_AUTH_TOKEN are both set. Using ANTHROPIC_API_KEY."
)


class MockRequestCall(Protocol):
    request: httpx2.Request


@pytest.fixture
def clean_env(monkeypatch: pytest.MonkeyPatch) -> pytest.MonkeyPatch:
    for var in _ALL_ENV:
        monkeypatch.delenv(var, raising=False)
    return monkeypatch


@pytest.fixture
def no_default_creds_file(monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path) -> None:
    """Point the config directory at an empty location so a real
    ~/.config/anthropic/ on the dev machine doesn't leak into tests.

    Patches `_config_dir` directly rather than setting `ANTHROPIC_CONFIG_DIR`
    so that `clean_env` (which deletes that env var) can't clobber the isolation.
    """
    empty = tmp_path / "empty-config-dir"
    empty.mkdir()
    monkeypatch.setattr("anthropic.lib.credentials._constants._config_dir", lambda: empty)


# Field names that live at the top level of the new nested config shape
# (outside the `authentication` object).
_TOP_LEVEL_CONFIG_KEYS = {"base_url", "organization_id", "workspace_id"}


def _migrate_legacy_config(flat: Dict[str, Any]) -> Dict[str, Any]:
    """Adapter: convert a flat legacy config dict into the new nested shape.

    Many tests in this file predate the schema migration and pass legacy
    flat configs like `{"type": "workload_identity", "federation_rule_id": ...}`.
    Rather than churn every caller, this helper translates at the test-helper
    layer — tests that want to assert against the new shape directly can
    pass a config dict that already contains an `"authentication"` key.
    """
    result: Dict[str, Any] = {}
    auth: Dict[str, Any] = {}
    for key, value in flat.items():
        if key == "type":
            continue
        if key in _TOP_LEVEL_CONFIG_KEYS:
            result[key] = value
        else:
            auth[key] = value

    # "external" used to mean "token already in credentials file, no
    # refresh" — the new schema expresses this as user_oauth without a
    # client_id (the key "external → user_oauth" both preserves the daemon
    # semantics and keeps auth-only fields like credentials_path intact).
    # "workload_identity" / "authorized_user" were renamed.
    auth["type"] = {
        "external": "user_oauth",
        "workload_identity": "oidc_federation",
        "authorized_user": "user_oauth",
    }.get(flat["type"], flat["type"])

    result["authentication"] = auth
    return result


def _write_profile(
    config_dir: pathlib.Path,
    profile: str,
    config: Dict[str, Any],
    credentials: Optional[Dict[str, Any]] = None,
) -> None:
    """Test helper: lay out `configs/<profile>.json` and optionally
    `credentials/<profile>.json` under `config_dir`.

    Accepts either the new nested `{"authentication": {...}}` shape or a
    legacy flat shape (`{"type": "workload_identity", ...}`) for backwards
    compatibility with the tests that predate the schema migration. Legacy
    inputs are translated via `_migrate_legacy_config` before being
    written to disk.

    Prepends `"type": "oauth_token"` to the credentials dict unless the
    caller already supplied a `type` key (so negative tests can override).
    """
    if "type" in config and "authentication" not in config:
        config = _migrate_legacy_config(config)
    (config_dir / "configs").mkdir(parents=True, exist_ok=True)
    config_path = config_dir / "configs" / f"{profile}.json"
    config_path.write_text(json.dumps(config))
    # The config reader refuses files that group or others can write.
    config_path.chmod(0o644)
    if credentials is not None:
        if "type" not in credentials:
            credentials = {"type": "oauth_token", **credentials}
        (config_dir / "credentials").mkdir(parents=True, exist_ok=True)
        creds_path = config_dir / "credentials" / f"{profile}.json"
        creds_path.write_text(json.dumps(credentials))
        # Match the 0o600 invariant the real credentials reader now enforces.
        creds_path.chmod(0o600)


# --------------------------------------------------------------------------- #
# Basic providers
# --------------------------------------------------------------------------- #


class TestAccessToken:
    def test_defaults(self) -> None:
        tok = AccessToken("abc")
        assert tok.token == "abc"
        assert tok.expires_at is None

    def test_with_expiry(self) -> None:
        tok = AccessToken("abc", expires_at=123)
        assert tok.expires_at == 123


class TestBaseURLBoundProvider:
    def test_deployment_bound_providers_implement_it(self) -> None:
        assert isinstance(_workload_credentials(), BaseURLBoundProvider)
        assert isinstance(CredentialsFile("default"), BaseURLBoundProvider)
        assert issubclass(InMemoryConfig, CredentialsFile)

    def test_other_providers_do_not(self) -> None:
        assert not isinstance(StaticToken("tok"), BaseURLBoundProvider)
        assert not isinstance(EnvToken(), BaseURLBoundProvider)


class TestStaticToken:
    def test_returns_token(self) -> None:
        p = StaticToken("sk-ant-oat01-static")
        assert p() == AccessToken("sk-ant-oat01-static", None)
        assert p().expires_at is None


class TestEnvToken:
    def test_reads_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", "env-token")
        assert EnvToken()().token == "env-token"

    def test_raises_when_missing(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
        with pytest.raises(AnthropicError, match="ANTHROPIC_AUTH_TOKEN"):
            EnvToken()()


class TestIdentityTokenFile:
    def test_rereads_on_each_call(self, tmp_path: pathlib.Path) -> None:
        f = tmp_path / "token"
        f.write_text("jwt-one\n")
        provider = IdentityTokenFile(f)
        assert provider() == "jwt-one"

        f.write_text("jwt-two\n")
        assert provider() == "jwt-two"

    def test_reads_env_var_path(self, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
        f = tmp_path / "token"
        f.write_text("from-env")
        monkeypatch.setenv("ANTHROPIC_IDENTITY_TOKEN_FILE", str(f))
        assert IdentityTokenFile()() == "from-env"

    def test_raises_when_no_path(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("ANTHROPIC_IDENTITY_TOKEN_FILE", raising=False)
        with pytest.raises(AnthropicError, match="ANTHROPIC_IDENTITY_TOKEN_FILE"):
            IdentityTokenFile()

    def test_raises_when_file_missing(self, tmp_path: pathlib.Path) -> None:
        path = tmp_path / "nope"
        with pytest.raises(IdentityTokenFileError, match="not found") as exc_info:
            IdentityTokenFile(path)()
        # Subclasses AnthropicError so existing handlers keep matching.
        assert isinstance(exc_info.value, CredentialsError)
        assert isinstance(exc_info.value, AnthropicError)
        assert exc_info.value.path == path
        assert isinstance(exc_info.value.__cause__, OSError)
        assert copy.copy(exc_info.value).path == path


class TestCredentialsFile:
    """All tests use `ANTHROPIC_CONFIG_DIR` to point at a tmp directory laid
    out as `configs/<profile>.json` + `credentials/<profile>.json`."""

    @pytest.fixture(autouse=True)
    def _isolate(self, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path) -> None:
        for var in _ALL_ENV:
            monkeypatch.delenv(var, raising=False)
        monkeypatch.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path))

    @pytest.fixture
    def windows_without_fchmod(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """`os.fchmod` doesn't exist on Windows before Python 3.13."""
        windows_os = SimpleNamespace(**{name: value for name, value in vars(os).items() if name != "fchmod"})
        windows_os.name = "nt"
        monkeypatch.setattr("anthropic.lib.credentials._providers.os", windows_os)

    # -- "type": "external" ------------------------------------------------

    def test_external(self, tmp_path: pathlib.Path) -> None:
        _write_profile(
            tmp_path,
            "default",
            config={"type": "external"},
            credentials={"access_token": "sk-ant-oat01-x", "expires_at": 1775000000},
        )
        tok = CredentialsFile()()
        assert tok.token == "sk-ant-oat01-x"
        assert tok.expires_at == 1775000000

    def test_external_no_expiry(self, tmp_path: pathlib.Path) -> None:
        _write_profile(tmp_path, "default", {"type": "external"}, {"access_token": "sk-ant-oat01-x"})
        assert CredentialsFile()().expires_at is None

    def test_external_rereads_credentials_on_each_call(self, tmp_path: pathlib.Path) -> None:
        """An external process rotates the credentials file; config stays fixed."""
        _write_profile(tmp_path, "default", {"type": "external"}, {"access_token": "first"})
        provider = CredentialsFile()
        assert provider().token == "first"

        # External rotation: rewrite credentials only.
        (tmp_path / "credentials" / "default.json").write_text(json.dumps({"access_token": "second"}))
        assert provider().token == "second"

    def test_external_missing_credentials_file(self, tmp_path: pathlib.Path) -> None:
        _write_profile(tmp_path, "default", {"type": "external"})  # no credentials file
        with pytest.raises(CredentialsError, match="Credentials file not found") as exc_info:
            CredentialsFile()()
        assert isinstance(exc_info.value, AnthropicError)

    def test_credentials_file_wrong_type_raises(self, tmp_path: pathlib.Path) -> None:
        _write_profile(
            tmp_path,
            "default",
            config={"type": "external"},
            credentials={"type": "something_else", "access_token": "x"},
        )
        with pytest.raises(
            AnthropicError,
            match="credentials file has type 'something_else'; expected 'oauth_token' for authentication.type 'user_oauth'",
        ):
            CredentialsFile()()

    def test_credentials_file_absent_type_is_lenient(self, tmp_path: pathlib.Path) -> None:
        """Hand-written credentials files without `type` are accepted."""
        _write_profile(tmp_path, "default", {"type": "external"})
        # Write credentials directly (bypass helper's type injection).
        (tmp_path / "credentials").mkdir(exist_ok=True)
        creds_path = tmp_path / "credentials" / "default.json"
        creds_path.write_text(json.dumps({"access_token": "no-type-field"}))
        creds_path.chmod(0o600)
        assert CredentialsFile()().token == "no-type-field"

    def test_unrecognized_top_level_keys_ignored(self, tmp_path: pathlib.Path) -> None:
        """Unknown top-level keys in both files are silently ignored (forward compat)."""
        _write_profile(
            tmp_path,
            "default",
            config={
                "type": "external",
                "_note": "test comment",
                "future_field": 123,
                "nested_future": {"a": [1, 2]},
            },
            credentials={
                "access_token": "tolerant",
                "expires_at": 1775000000,
                "_note": "creds comment",
                "future_field": 123,
            },
        )
        tok = CredentialsFile()()
        assert tok.token == "tolerant"
        assert tok.expires_at == 1775000000

    # -- "type": "workload_identity" --------------------------------------

    @pytest.mark.respx(base_url=BASE_URL)
    def test_workload_identity_dispatch(self, respx_mock: MockRouter, tmp_path: pathlib.Path) -> None:
        jwt_path = tmp_path / "jwt"
        jwt_path.write_text("ext-jwt-from-file")

        # workload_identity needs no credentials file — config is sufficient.
        _write_profile(
            tmp_path,
            "default",
            config={
                "type": "workload_identity",
                "identity_token": {"source": "file", "path": str(jwt_path)},
                "federation_rule_id": "fdrl_file",
                "organization_id": "org-from-file",
                "service_account_id": "svac_file",
            },
        )

        token_route = respx_mock.post(TOKEN_ENDPOINT).mock(
            return_value=httpx2.Response(200, json={"access_token": "exch_tok", "expires_in": 3600})
        )

        provider = CredentialsFile()
        tok = provider()
        assert tok.token == "exch_tok"
        assert tok.expires_at is not None and tok.expires_at > time.time()

        assert token_route.call_count == 1
        body = json.loads(cast("list[MockRequestCall]", token_route.calls)[0].request.content)
        assert body["grant_type"] == GRANT_TYPE_JWT_BEARER
        assert body["assertion"] == "ext-jwt-from-file"
        assert body["federation_rule_id"] == "fdrl_file"
        assert body["organization_id"] == "org-from-file"
        assert body["service_account_id"] == "svac_file"
        assert "workspace_id" not in body
        assert "scope" not in body

        # Disk cache: the exchange wrote credentials/<profile>.json with 0600
        # perms, so the second call returns the cached token without hitting
        # the network. Delegate is still cached on the provider.
        provider()
        assert token_route.call_count == 1
        assert provider._workload_delegate is not None  # pyright: ignore[reportPrivateUsage]
        cached = json.loads((tmp_path / "credentials" / "default.json").read_text())
        assert cached["version"] == "1.0"
        assert cached["type"] == "oauth_token"
        assert cached["access_token"] == "exch_tok"
        assert isinstance(cached["expires_at"], int)

    @pytest.mark.respx()
    def test_bind_base_url_precedence(self, respx_mock: MockRouter, tmp_path: pathlib.Path) -> None:
        """`bind_base_url` slots between the config file's own `base_url`
        field and the hard-coded default: config → bound → default."""
        jwt_path = tmp_path / "jwt"
        jwt_path.write_text("j")
        bound = "https://bound.example"

        def write(profile: str, *, with_base_url: Optional[str]) -> None:
            cfg: Dict[str, Any] = {
                "type": "workload_identity",
                "identity_token": {"source": "file", "path": str(jwt_path)},
                "federation_rule_id": "fdrl_x",
                "organization_id": "org",
            }
            if with_base_url is not None:
                cfg["base_url"] = with_base_url
            _write_profile(tmp_path, profile, config=cfg)

        # config omits base_url, no bind → DEFAULT_BASE_URL
        write("p0", with_base_url=None)
        respx_mock.post(TOKEN_URL).mock(return_value=httpx2.Response(200, json={"access_token": "t", "expires_in": 60}))
        CredentialsFile("p0")()
        assert str(cast("list[MockRequestCall]", respx_mock.calls)[-1].request.url) == TOKEN_URL

        # config omits base_url + bound → bound
        write("p1", with_base_url=None)
        respx_mock.post(f"{bound}{TOKEN_ENDPOINT}").mock(
            return_value=httpx2.Response(200, json={"access_token": "t", "expires_in": 60})
        )
        creds = CredentialsFile("p1")
        creds.bind_base_url(bound)
        creds()
        assert str(cast("list[MockRequestCall]", respx_mock.calls)[-1].request.url) == f"{bound}{TOKEN_ENDPOINT}"

        # config has base_url + bound → config wins
        write("p2", with_base_url="https://from-config.example")
        respx_mock.post(f"https://from-config.example{TOKEN_ENDPOINT}").mock(
            return_value=httpx2.Response(200, json={"access_token": "t", "expires_in": 60})
        )
        creds = CredentialsFile("p2")
        creds.bind_base_url(bound)
        creds()
        assert (
            str(cast("list[MockRequestCall]", respx_mock.calls)[-1].request.url)
            == f"https://from-config.example{TOKEN_ENDPOINT}"
        )

        # re-entrancy: bind_base_url called *after* _load_config() re-resolves
        # in place — the last bind wins when the config file doesn't pin a host.
        write("p3", with_base_url=None)
        creds = CredentialsFile("p3")
        creds.extra_headers()  # forces _load_config()
        creds.bind_base_url("https://first.example")
        creds.bind_base_url("https://second.example")
        assert creds._base_url == "https://second.example"  # type: ignore[attr-defined]
        # eager scheme validation — http:// rejected at bind time, before load
        with pytest.raises(AnthropicError, match="https"):
            CredentialsFile("p3").bind_base_url("http://evil.example")

    @pytest.mark.respx()
    def test_for_base_url_federation_profile(self, respx_mock: MockRouter, tmp_path: pathlib.Path) -> None:
        """A second host gets its own provider exchanging there; the original
        keeps exchanging at the first host, and only the original uses the
        profile's on-disk cache."""
        jwt_path = tmp_path / "jwt"
        jwt_path.write_text("ext-jwt")
        _write_profile(
            tmp_path,
            "fed",
            {
                "type": "workload_identity",
                "identity_token": {"source": "file", "path": str(jwt_path)},
                "federation_rule_id": "fdrl_01abc",
                "organization_id": "org-uuid",
            },
        )
        _mock_token_exchange(respx_mock, BASE_URL, "tok-primary")
        _mock_token_exchange(respx_mock, OTHER_BASE_URL, "tok-other")
        creds = CredentialsFile("fed")
        assert creds.for_base_url(BASE_URL) is creds
        assert creds.for_base_url(f"{BASE_URL}/") is creds
        other = creds.for_base_url(OTHER_BASE_URL)
        assert other is not creds

        assert other().token == "tok-other"
        assert not (tmp_path / "credentials" / "fed.json").exists()
        assert creds().token == "tok-primary"
        assert json.loads((tmp_path / "credentials" / "fed.json").read_text())["access_token"] == "tok-primary"
        # The other host's provider never consults the file the original wrote.
        assert other().token == "tok-other"
        assert [str(r.url) for r in _requests_to(respx_mock, OTHER_BASE_URL)] == [OTHER_TOKEN_URL, OTHER_TOKEN_URL]
        assert [str(r.url) for r in _requests_to(respx_mock, BASE_URL)] == [TOKEN_URL]

    def test_for_base_url_returns_self_when_bind_is_moot(self, tmp_path: pathlib.Path) -> None:
        """No per-host provider is made when the bind can't change where the
        tokens come from: the profile pins its own `base_url`, or it is a
        user_oauth profile whose refresh token is tied to the issuing host."""
        _write_profile(
            tmp_path,
            "pinned",
            {"type": "workload_identity", "federation_rule_id": "fdrl_x", "base_url": "https://pinned.example"},
        )
        pinned = CredentialsFile("pinned")
        assert pinned.for_base_url(BASE_URL) is pinned
        assert pinned.for_base_url(OTHER_BASE_URL) is pinned

        _write_profile(tmp_path, "oauth", {"type": "authorized_user", "client_id": "cid"})
        oauth = CredentialsFile("oauth")
        assert oauth.for_base_url(BASE_URL) is oauth
        assert oauth.for_base_url(OTHER_BASE_URL) is oauth

    @pytest.mark.respx(base_url=BASE_URL)
    @pytest.mark.usefixtures("windows_without_fchmod")
    def test_workload_identity_disk_cache_without_fchmod(self, respx_mock: MockRouter, tmp_path: pathlib.Path) -> None:
        jwt_path = tmp_path / "jwt"
        jwt_path.write_text("j")
        _write_profile(
            tmp_path,
            "default",
            config={
                "type": "workload_identity",
                "identity_token": {"source": "file", "path": str(jwt_path)},
                "federation_rule_id": "fdrl_x",
                "organization_id": "org",
            },
        )
        token_route = respx_mock.post(TOKEN_ENDPOINT).mock(
            return_value=httpx2.Response(200, json={"access_token": "exch_tok", "expires_in": 3600})
        )

        assert CredentialsFile()().token == "exch_tok"
        assert CredentialsFile()().token == "exch_tok"
        assert token_route.call_count == 1

    @pytest.mark.respx(base_url=BASE_URL)
    def test_workload_identity_disk_cache_stale_reexchange(
        self, respx_mock: MockRouter, tmp_path: pathlib.Path
    ) -> None:
        """A stale on-disk credentials file is ignored — fresh exchange happens
        and the file is rewritten."""
        jwt_path = tmp_path / "jwt"
        jwt_path.write_text("ext-jwt")
        _write_profile(
            tmp_path,
            "default",
            config={
                "type": "workload_identity",
                "identity_token": {"source": "file", "path": str(jwt_path)},
                "federation_rule_id": "fdrl_x",
                "organization_id": "org_x",
            },
            credentials={"access_token": "stale-tok", "expires_at": int(time.time()) - 1},
        )
        token_route = respx_mock.post(TOKEN_ENDPOINT).mock(
            return_value=httpx2.Response(200, json={"access_token": "fresh-tok", "expires_in": 600})
        )
        tok = CredentialsFile()()
        assert tok.token == "fresh-tok"
        assert token_route.call_count == 1
        rewritten = json.loads((tmp_path / "credentials" / "default.json").read_text())
        assert rewritten["access_token"] == "fresh-tok"

    @pytest.mark.respx(base_url=BASE_URL)
    def test_workload_identity_disk_cache_corrupt_expires_at_reexchange(
        self, respx_mock: MockRouter, tmp_path: pathlib.Path
    ) -> None:
        """A non-numeric expires_at in the on-disk credentials file falls
        through to re-exchange instead of raising."""
        jwt_path = tmp_path / "jwt"
        jwt_path.write_text("ext-jwt")
        _write_profile(
            tmp_path,
            "default",
            config={
                "type": "workload_identity",
                "identity_token": {"source": "file", "path": str(jwt_path)},
                "federation_rule_id": "fdrl_x",
                "organization_id": "org_x",
            },
            credentials={"access_token": "stale-tok", "expires_at": "not-a-number"},
        )
        token_route = respx_mock.post(TOKEN_ENDPOINT).mock(
            return_value=httpx2.Response(200, json={"access_token": "fresh-tok", "expires_in": 600})
        )
        tok = CredentialsFile()()
        assert tok.token == "fresh-tok"
        assert token_route.call_count == 1

    def test_workload_identity_missing_required_fields(self, tmp_path: pathlib.Path) -> None:
        _write_profile(tmp_path, "default", {"type": "workload_identity", "federation_rule_id": "fdrl_x"})
        with pytest.raises(
            WorkloadIdentityError, match="'authentication.federation_rule_id' and top-level 'organization_id'"
        ):
            CredentialsFile()()

    @pytest.mark.respx(base_url=BASE_URL)
    def test_workload_delegate_borrows_parent_http_client(self, respx_mock: MockRouter, tmp_path: pathlib.Path) -> None:
        """The workload delegate must borrow CredentialsFile's owned httpx2.Client
        rather than creating its own. CredentialsFile.close() then has a single
        client to release; if a refactor regresses this and the delegate creates
        its own pool, this test catches it before close() starts leaking sockets."""
        jwt_path = tmp_path / "jwt"
        jwt_path.write_text("ext-jwt")
        _write_profile(
            tmp_path,
            "default",
            config={
                "type": "workload_identity",
                "identity_token": {"source": "file", "path": str(jwt_path)},
                "federation_rule_id": "fdrl_x",
                "organization_id": "00000000-0000-0000-0000-000000000000",
            },
        )
        respx_mock.post(TOKEN_ENDPOINT).mock(
            return_value=httpx2.Response(200, json={"access_token": "t", "expires_in": 60})
        )
        provider = CredentialsFile()
        provider()
        delegate = provider._workload_delegate  # pyright: ignore[reportPrivateUsage]
        assert delegate is not None
        # The delegate must NOT own its httpx2.Client — that would mean we have
        # two pools to track and close().
        assert delegate._owns_http_client is False  # pyright: ignore[reportPrivateUsage]
        # Both objects share the same client instance.
        assert delegate._http_client is provider._get_http_client()  # pyright: ignore[reportPrivateUsage]
        provider.close()

    def test_workload_identity_unknown_source_raises(self, tmp_path: pathlib.Path) -> None:
        _write_profile(
            tmp_path,
            "default",
            {
                "type": "workload_identity",
                "federation_rule_id": "f",
                "organization_id": "o",
                "identity_token": {"source": "url", "url": "https://example.com/token"},
            },
        )
        with pytest.raises(AnthropicError, match="identity_token source 'url' is not supported"):
            CredentialsFile()()

    def test_workload_identity_token_omitted_uses_env(
        self, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        jwt_path = tmp_path / "jwt"
        jwt_path.write_text("via-env-chain")
        monkeypatch.setenv("ANTHROPIC_IDENTITY_TOKEN_FILE", str(jwt_path))

        _write_profile(
            tmp_path, "default", {"type": "workload_identity", "federation_rule_id": "f", "organization_id": "o"}
        )

        provider = CredentialsFile()
        # Building the delegate succeeds (provider resolved via env); we don't
        # need to exercise the HTTP call here.
        provider._load_config()  # pyright: ignore[reportPrivateUsage]
        delegate = provider._build_workload_delegate(  # pyright: ignore[reportPrivateUsage]
            provider._auth_block()  # pyright: ignore[reportPrivateUsage]
        )
        assert delegate._identity_token_provider() == "via-env-chain"  # pyright: ignore[reportPrivateUsage]

    # -- "type": "authorized_user" ----------------------------------------

    @pytest.mark.respx(base_url=BASE_URL)
    def test_authorized_user_refresh_and_writeback(self, respx_mock: MockRouter, tmp_path: pathlib.Path) -> None:
        """Refresh writes back to credentials/ only — configs/ stays untouched."""
        _write_profile(
            tmp_path,
            "default",
            config={"type": "authorized_user", "client_id": "cid", "scope": "x:y"},
            credentials={
                "access_token": "old-tok",
                "expires_at": int(time.time()) - 1,
                "refresh_token": "refresh-old",
            },
        )

        refresh_route = respx_mock.post(TOKEN_ENDPOINT).mock(
            return_value=httpx2.Response(
                200, json={"access_token": "new-tok", "expires_in": 3600, "refresh_token": "refresh-new"}
            )
        )

        tok = CredentialsFile()()
        assert tok.token == "new-tok"
        assert tok.expires_at is not None and tok.expires_at > time.time()

        assert refresh_route.call_count == 1
        body = json.loads(cast("list[MockRequestCall]", refresh_route.calls)[0].request.content)
        assert body == {"grant_type": "refresh_token", "refresh_token": "refresh-old", "client_id": "cid"}

        # Credentials file was rewritten — expires_at is unix int seconds
        creds_file = tmp_path / "credentials" / "default.json"
        rewritten = json.loads(creds_file.read_text())
        assert rewritten["version"] == "1.0"
        assert rewritten["type"] == "oauth_token"
        assert rewritten["access_token"] == "new-tok"
        assert rewritten["refresh_token"] == "refresh-new"
        assert isinstance(rewritten["expires_at"], int)
        assert rewritten["expires_at"] > time.time()
        assert not creds_file.with_suffix(".json.tmp").exists()

        # Config file was NOT touched
        config_after = json.loads((tmp_path / "configs" / "default.json").read_text())
        assert config_after == {
            "authentication": {
                "type": "user_oauth",
                "client_id": "cid",
                "scope": "x:y",
            }
        }

    @pytest.mark.respx(base_url=BASE_URL)
    @pytest.mark.usefixtures("windows_without_fchmod")
    def test_authorized_user_refresh_writeback_without_fchmod(
        self, respx_mock: MockRouter, tmp_path: pathlib.Path
    ) -> None:
        _write_profile(
            tmp_path,
            "default",
            config={"type": "authorized_user", "client_id": "cid"},
            credentials={
                "access_token": "old-tok",
                "expires_at": int(time.time()) - 1,
                "refresh_token": "refresh-old",
            },
        )
        respx_mock.post(TOKEN_ENDPOINT).mock(
            return_value=httpx2.Response(
                200, json={"access_token": "new-tok", "expires_in": 3600, "refresh_token": "refresh-new"}
            )
        )

        assert CredentialsFile()().token == "new-tok"

        creds_file = tmp_path / "credentials" / "default.json"
        rewritten = json.loads(creds_file.read_text())
        assert rewritten["access_token"] == "new-tok"
        assert rewritten["refresh_token"] == "refresh-new"

    def test_authorized_user_fresh_token_no_refresh(self, tmp_path: pathlib.Path) -> None:
        _write_profile(
            tmp_path,
            "default",
            config={"type": "authorized_user"},
            credentials={
                "access_token": "still-good",
                "expires_at": int(time.time()) + 3600,
                "refresh_token": "refresh-old",
            },
        )
        tok = CredentialsFile()()
        assert tok.token == "still-good"

    @pytest.mark.respx(base_url=BASE_URL)
    def test_authorized_user_refresh_failure(self, respx_mock: MockRouter, tmp_path: pathlib.Path) -> None:
        _write_profile(
            tmp_path,
            "default",
            config={"type": "authorized_user", "client_id": "cid"},
            credentials={"access_token": "old", "expires_at": int(time.time()) - 1, "refresh_token": "rt"},
        )
        respx_mock.post(TOKEN_ENDPOINT).mock(return_value=httpx2.Response(400, json={"error": "invalid_grant"}))
        with pytest.raises(WorkloadIdentityError, match="refresh failed"):
            CredentialsFile()()

    def test_user_oauth_without_client_id_is_static(self, tmp_path: pathlib.Path) -> None:
        """user_oauth without a client_id is the `external` pattern: the
        credentials file is externally rotated, the SDK re-reads it on every
        call, no refresh grant is attempted. The spec merged this use case
        into user_oauth — a client_id is the opt-in signal for refresh."""
        _write_profile(
            tmp_path,
            "default",
            config={"type": "authorized_user"},  # migrates to user_oauth, no client_id
            credentials={
                "access_token": "daemon-minted",
                "expires_at": int(time.time()) + 3600,
            },
        )
        tok = CredentialsFile()()
        assert tok.token == "daemon-minted"

    @pytest.mark.respx(base_url=BASE_URL)
    def test_authorized_user_refresh_beta_headers(self, respx_mock: MockRouter, tmp_path: pathlib.Path) -> None:
        """refresh_token POST must carry oauth-2025-04-20 but NOT
        oidc-federation-2026-04-01."""
        _write_profile(
            tmp_path,
            "default",
            config={"type": "authorized_user", "client_id": "cid"},
            credentials={
                "access_token": "old",
                "expires_at": int(time.time()) - 1,
                "refresh_token": "refresh-old",
            },
        )
        refresh_route = respx_mock.post(TOKEN_ENDPOINT).mock(
            return_value=httpx2.Response(200, json={"access_token": "new-tok", "expires_in": 3600})
        )
        CredentialsFile()()
        req = cast("list[MockRequestCall]", refresh_route.calls)[0].request
        beta_flags = {f.strip() for f in req.headers["anthropic-beta"].split(",")}
        assert OAUTH_API_BETA_HEADER in beta_flags
        assert FEDERATION_BETA_HEADER not in beta_flags
        assert req.headers["User-Agent"] == f"anthropic-python/{__version__}"

    def test_user_oauth_with_client_id_missing_refresh_token(self, tmp_path: pathlib.Path) -> None:
        """A user_oauth profile that has a client_id (refresh mode) but no
        refresh_token in the credentials file can't actually refresh — raise
        a clear error rather than 401-looping."""
        _write_profile(
            tmp_path,
            "default",
            config={"type": "authorized_user", "client_id": "cid"},
            credentials={"access_token": "x", "expires_at": int(time.time()) - 1},
        )
        with pytest.raises(WorkloadIdentityError, match="'refresh_token'"):
            CredentialsFile()()

    # -- common error paths -----------------------------------------------

    def test_unknown_type(self, tmp_path: pathlib.Path) -> None:
        _write_profile(tmp_path, "default", {"type": "mystery"})
        with pytest.raises(AnthropicError, match="Unknown authentication.type"):
            CredentialsFile()()

    def test_missing_config_file(self, tmp_path: pathlib.Path) -> None:
        # configs/ dir exists but profile file doesn't
        (tmp_path / "configs").mkdir()
        with pytest.raises(AnthropicError, match="Config file not found"):
            CredentialsFile("nonexistent")()

    def test_default_credentials_explicit_env_propagates_error(
        self, tmp_path: pathlib.Path, clean_env: pytest.MonkeyPatch
    ) -> None:
        """When ANTHROPIC_PROFILE or ANTHROPIC_CONFIG_DIR is set explicitly, a
        broken config file surfaces immediately — not swallowed into a 'no auth
        configured' misdirection."""
        clean_env.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path))
        clean_env.setenv("ANTHROPIC_PROFILE", "broken")
        (tmp_path / "configs").mkdir()
        (tmp_path / "configs" / "broken.json").write_text("this is not JSON")
        (tmp_path / "configs" / "broken.json").chmod(0o644)
        with pytest.raises(AnthropicError, match="not valid JSON"):
            default_credentials()

    # -- security: HTTPS enforcement --------------------------------------

    def test_config_base_url_http_rejected(self, tmp_path: pathlib.Path) -> None:
        """A config file that specifies base_url=http://evil is rejected so a
        malicious config can't exfiltrate the assertion or refresh token."""
        _write_profile(
            tmp_path,
            "default",
            {"type": "external", "base_url": "http://evil.example.com"},
            {"access_token": "x"},
        )
        with pytest.raises(AnthropicError, match="must use https"):
            CredentialsFile()()

    def test_config_base_url_localhost_http_allowed(self, tmp_path: pathlib.Path) -> None:
        """Localhost HTTP is allowed for local testing."""
        _write_profile(
            tmp_path,
            "default",
            {"type": "external", "base_url": "http://localhost:8080"},
            {"access_token": "x", "expires_at": int(time.time()) + 3600},
        )
        assert CredentialsFile()().token == "x"

    def test_workload_identity_http_rejected(self) -> None:
        from anthropic.lib.credentials import WorkloadIdentityCredentials

        creds = WorkloadIdentityCredentials(
            identity_token_provider=lambda: "j",
            federation_rule_id="fdrl_x",
            organization_id="00000000-0000-0000-0000-000000000000",
        )
        with pytest.raises(AnthropicError, match="must use https"):
            creds.bind_base_url("http://evil.example.com")

    # -- security: profile-name validation --------------------------------

    def test_profile_name_path_traversal_rejected(self) -> None:
        with pytest.raises(AnthropicError, match="path separators"):
            CredentialsFile(profile="evil/shadow")()

    def test_profile_name_leading_dot_rejected(self) -> None:
        with pytest.raises(AnthropicError, match="must not start with a dot"):
            CredentialsFile(profile=".hidden")()

    def test_profile_name_empty_rejected(self) -> None:
        with pytest.raises(AnthropicError, match="must not be empty"):
            CredentialsFile(profile="")()

    # -- security: credentials file permissions ---------------------------

    @pytest.mark.parametrize("mode", [0o644, 0o640, 0o604, 0o660, 0o620, 0o602])
    def test_credentials_file_group_or_other_access_rejected(self, tmp_path: pathlib.Path, mode: int) -> None:
        if os.name != "posix":
            pytest.skip("POSIX mode bits only")
        _write_profile(tmp_path, "default", {"type": "external"}, {"access_token": "x"})
        (tmp_path / "credentials" / "default.json").chmod(mode)
        with pytest.raises(AnthropicError, match=rf"accessible by group or others \(mode {mode:#o}\)"):
            CredentialsFile()()

    def test_credentials_file_owner_only_accepted(self, tmp_path: pathlib.Path) -> None:
        if os.name != "posix":
            pytest.skip("POSIX mode bits only")
        _write_profile(
            tmp_path,
            "default",
            {"type": "external"},
            {"access_token": "x", "expires_at": int(time.time()) + 3600},
        )
        (tmp_path / "credentials" / "default.json").chmod(0o600)
        assert CredentialsFile()().token == "x"

    def test_credentials_file_symlink_rejected(self, tmp_path: pathlib.Path) -> None:
        if os.name != "posix":
            pytest.skip("symlink semantics")
        _write_profile(tmp_path, "default", {"type": "external"}, {"access_token": "x"})
        real = tmp_path / "credentials" / "default.json"
        target = tmp_path / "real-secret.json"
        target.write_text(real.read_text())
        target.chmod(0o600)
        real.unlink()
        real.symlink_to(target)
        with pytest.raises(AnthropicError, match="symlink"):
            CredentialsFile()()

    # -- security: config file permissions --------------------------------

    @pytest.mark.parametrize("mode", [0o664, 0o646, 0o666, 0o620, 0o602], ids=oct)
    def test_config_file_group_or_other_writable_rejected(self, tmp_path: pathlib.Path, mode: int) -> None:
        if os.name != "posix":
            pytest.skip("POSIX mode bits only")
        _write_profile(tmp_path, "default", {"type": "external"}, {"access_token": "x"})
        (tmp_path / "configs" / "default.json").chmod(mode)
        with pytest.raises(AnthropicError, match=rf"writable by group or others \(mode {mode:#o}\)"):
            CredentialsFile()()

    @pytest.mark.parametrize("mode", [0o644, 0o640, 0o600], ids=oct)
    def test_config_file_not_writable_by_others_accepted(self, tmp_path: pathlib.Path, mode: int) -> None:
        if os.name != "posix":
            pytest.skip("POSIX mode bits only")
        _write_profile(
            tmp_path,
            "default",
            {"type": "external"},
            {"access_token": "x", "expires_at": int(time.time()) + 3600},
        )
        (tmp_path / "configs" / "default.json").chmod(mode)
        assert CredentialsFile()().token == "x"

    def test_config_file_symlink_checks_target_mode(self, tmp_path: pathlib.Path) -> None:
        if os.name != "posix":
            pytest.skip("symlink semantics")
        _write_profile(
            tmp_path,
            "default",
            {"type": "external"},
            {"access_token": "x", "expires_at": int(time.time()) + 3600},
        )
        # Like a Kubernetes ConfigMap volume, where each file is a symlink into `..data/`.
        link = tmp_path / "configs" / "default.json"
        target = tmp_path / "configs" / "..data" / "default.json"
        target.parent.mkdir()
        link.rename(target)
        link.symlink_to(pathlib.Path("..data") / "default.json")
        target.chmod(0o644)
        assert CredentialsFile()().token == "x"

        target.chmod(0o666)
        with pytest.raises(AnthropicError, match="writable by group or others"):
            CredentialsFile()()

    def test_config_file_symlink_outside_config_dir_rejected(
        self, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        if os.name != "posix":
            pytest.skip("symlink semantics")
        config_dir = tmp_path / "config-dir"
        monkeypatch.setenv("ANTHROPIC_CONFIG_DIR", str(config_dir))
        _write_profile(config_dir, "default", {"type": "external"}, {"access_token": "x"})
        link = config_dir / "configs" / "default.json"
        target = tmp_path / "elsewhere.json"
        link.rename(target)
        link.symlink_to(target)
        with pytest.raises(AnthropicError, match="escapes config directory"):
            CredentialsFile()()

    # -- security: redacted error bodies ----------------------------------

    def test_workload_identity_error_body_redacted(self) -> None:
        from anthropic.lib.credentials._workload import _redact_body

        # Long string truncated.
        long = "sensitive_" * 100
        result = _redact_body(long)
        assert isinstance(result, str)
        assert len(result) < len(long)
        assert "... <" in result

        # Dict keeps only OAuth standard error fields; the assertion is dropped.
        dirty = {
            "error": "invalid_grant",
            "error_description": "token expired",
            "assertion": "eyJleHAmple.jwt.sensitive",
            "refresh_token": "rt_sensitive",
        }
        cleaned = _redact_body(dirty)
        assert cleaned == {"error": "invalid_grant", "error_description": "token expired"}

    def test_bad_config_json(self, tmp_path: pathlib.Path) -> None:
        (tmp_path / "configs").mkdir()
        (tmp_path / "configs" / "default.json").write_text("{not json")
        (tmp_path / "configs" / "default.json").chmod(0o644)
        with pytest.raises(AnthropicError, match="not valid JSON"):
            CredentialsFile()()

    # -- profiles & paths --------------------------------------------------

    def test_explicit_profile(self, tmp_path: pathlib.Path) -> None:
        _write_profile(tmp_path, "work", {"type": "external"}, {"access_token": "work-tok"})
        _write_profile(tmp_path, "default", {"type": "external"}, {"access_token": "default-tok"})
        assert CredentialsFile("work")().token == "work-tok"
        assert CredentialsFile()().token == "default-tok"

    def test_profile_from_env(self, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
        _write_profile(tmp_path, "from-env", {"type": "external"}, {"access_token": "env-tok"})
        monkeypatch.setenv("ANTHROPIC_PROFILE", "from-env")
        assert CredentialsFile()().token == "env-tok"

    def test_profile_from_active_config(self, tmp_path: pathlib.Path) -> None:
        _write_profile(tmp_path, "pointed-at", {"type": "external"}, {"access_token": "active-tok"})
        (tmp_path / "active_config").write_text("pointed-at\n")
        assert CredentialsFile()().token == "active-tok"

    def test_env_overrides_active_config(self, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
        _write_profile(tmp_path, "from-env", {"type": "external"}, {"access_token": "env-tok"})
        _write_profile(tmp_path, "from-file", {"type": "external"}, {"access_token": "file-tok"})
        (tmp_path / "active_config").write_text("from-file")
        monkeypatch.setenv("ANTHROPIC_PROFILE", "from-env")
        assert CredentialsFile()().token == "env-tok"

    def test_credentials_path_override(self, tmp_path: pathlib.Path) -> None:
        """Config's `credentials_path` field redirects to a custom location."""
        custom = tmp_path / "elsewhere" / "secrets.json"
        custom.parent.mkdir()
        custom.write_text(json.dumps({"access_token": "redirected"}))
        custom.chmod(0o600)

        _write_profile(tmp_path, "default", {"type": "external", "credentials_path": str(custom)})
        assert CredentialsFile()().token == "redirected"

    @pytest.mark.respx(base_url="https://from-config.example.com")
    def test_base_url_from_config(self, respx_mock: MockRouter, tmp_path: pathlib.Path) -> None:
        """Config `base_url` is used when no ctor override is given."""
        jwt_path = tmp_path / "jwt"
        jwt_path.write_text("x")
        _write_profile(
            tmp_path,
            "default",
            {
                "type": "workload_identity",
                "base_url": "https://from-config.example.com",
                "identity_token": {"source": "file", "path": str(jwt_path)},
                "federation_rule_id": "f",
                "organization_id": "o",
            },
        )
        token_route = respx_mock.post("/v1/oauth/token").mock(
            return_value=httpx2.Response(200, json={"access_token": "tok", "expires_in": 3600})
        )
        CredentialsFile()()  # no base_url ctor arg → config wins
        assert str(cast("list[MockRequestCall]", token_route.calls)[0].request.url).startswith(
            "https://from-config.example.com/"
        )

    # -- review fixes -----------------------------------------------------

    def test_chain_and_class_agree_on_profile(self, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """default_credentials() and CredentialsFile() resolve to the same profile."""
        _write_profile(tmp_path, "agreed", {"type": "external"}, {"access_token": "x"})
        monkeypatch.setenv("ANTHROPIC_PROFILE", "agreed")

        result = default_credentials()
        assert result is not None
        chain = result.provider
        direct = CredentialsFile()
        assert isinstance(chain, CredentialsFile)
        assert chain.profile == direct.profile == "agreed"
        assert chain.config_path == direct.config_path


# --------------------------------------------------------------------------- #
# WorkloadIdentityCredentials
# --------------------------------------------------------------------------- #


class TestWorkloadIdentityCredentials:
    @pytest.mark.respx()
    def test_exchange(self, respx_mock: MockRouter) -> None:
        respx_mock.post(TOKEN_URL).mock(
            return_value=httpx2.Response(
                200,
                json={"access_token": "sk-ant-oat01-test", "token_type": "Bearer", "expires_in": 600},
            )
        )

        creds = WorkloadIdentityCredentials(
            identity_token_provider=lambda: "ext.jwt.value",
            federation_rule_id="fdrl_01abc",
            organization_id="00000000-0000-0000-0000-000000000000",
        )

        before = time.time()
        token = creds()
        after = time.time()

        assert token.token == "sk-ant-oat01-test"
        assert token.expires_at is not None
        assert before + 600 - 2 <= token.expires_at <= after + 600 + 2

        calls = cast("list[MockRequestCall]", respx_mock.calls)
        assert len(calls) == 1
        req = calls[0].request
        beta_flags = {f.strip() for f in req.headers["anthropic-beta"].split(",")}
        assert OAUTH_API_BETA_HEADER in beta_flags
        assert FEDERATION_BETA_HEADER in beta_flags
        assert req.headers["User-Agent"] == f"anthropic-python/{__version__}"
        body = json.loads(req.content)
        assert body["grant_type"] == GRANT_TYPE_JWT_BEARER
        assert body["assertion"] == "ext.jwt.value"
        assert body["federation_rule_id"] == "fdrl_01abc"
        assert body["organization_id"] == "00000000-0000-0000-0000-000000000000"
        assert "service_account_id" not in body
        assert "workspace_id" not in body
        assert "scope" not in body

    @pytest.mark.respx()
    def test_service_account_included(self, respx_mock: MockRouter) -> None:
        respx_mock.post(TOKEN_URL).mock(return_value=httpx2.Response(200, json={"access_token": "t", "expires_in": 60}))
        creds = WorkloadIdentityCredentials(
            identity_token_provider=lambda: "j",
            federation_rule_id="fdrl_01abc",
            organization_id="org",
            service_account_id="svac_01xyz",
        )
        creds()
        body = json.loads(cast("list[MockRequestCall]", respx_mock.calls)[0].request.content)
        assert body["service_account_id"] == "svac_01xyz"
        assert "scope" not in body

    @pytest.mark.respx()
    def test_workspace_id_included(self, respx_mock: MockRouter) -> None:
        respx_mock.post(TOKEN_URL).mock(return_value=httpx2.Response(200, json={"access_token": "t", "expires_in": 60}))
        creds = WorkloadIdentityCredentials(
            identity_token_provider=lambda: "j",
            federation_rule_id="fdrl_01abc",
            organization_id="org",
            workspace_id="wrkspc_01abc",
        )
        creds()
        body = json.loads(cast("list[MockRequestCall]", respx_mock.calls)[0].request.content)
        assert body["workspace_id"] == "wrkspc_01abc"

    @pytest.mark.respx()
    def test_workspace_id_default_sentinel(self, respx_mock: MockRouter) -> None:
        respx_mock.post(TOKEN_URL).mock(return_value=httpx2.Response(200, json={"access_token": "t", "expires_in": 60}))
        creds = WorkloadIdentityCredentials(
            identity_token_provider=lambda: "j",
            federation_rule_id="fdrl_01abc",
            organization_id="org",
            workspace_id="default",
        )
        creds()
        body = json.loads(cast("list[MockRequestCall]", respx_mock.calls)[0].request.content)
        assert body["workspace_id"] == "default"

    @pytest.mark.respx()
    def test_scope_is_display_only(self, respx_mock: MockRouter) -> None:
        """`scope` is stored on the provider for parity but never sent on the
        wire — the server derives effective scope from the federation rule."""
        respx_mock.post(TOKEN_URL).mock(return_value=httpx2.Response(200, json={"access_token": "t", "expires_in": 60}))
        creds = WorkloadIdentityCredentials(
            identity_token_provider=lambda: "j",
            federation_rule_id="fdrl_x",
            organization_id="org",
            scope="api:read api:write",
        )
        creds()
        assert creds.scope == "api:read api:write"
        body = json.loads(cast("list[MockRequestCall]", respx_mock.calls)[0].request.content)
        assert "scope" not in body

    @pytest.mark.respx()
    def test_exchange_federation_assertion_helper(self, respx_mock: MockRouter) -> None:
        respx_mock.post(TOKEN_URL).mock(
            return_value=httpx2.Response(200, json={"access_token": "sk-ant-oat01-one", "expires_in": 600})
        )
        token = exchange_federation_assertion(
            assertion="ext.jwt.value",
            federation_rule_id="fdrl_x",
            organization_id="org_x",
            workspace_id="wrkspc_x",
        )
        assert token.token == "sk-ant-oat01-one"
        req = cast("list[MockRequestCall]", respx_mock.calls)[0].request
        body = json.loads(req.content)
        assert body["assertion"] == "ext.jwt.value"
        assert body["federation_rule_id"] == "fdrl_x"
        assert body["workspace_id"] == "wrkspc_x"

    @pytest.mark.respx()
    def test_bind_base_url(self, respx_mock: MockRouter) -> None:
        """`bind_base_url` sets the token-exchange URL; unbound → `DEFAULT_BASE_URL`."""
        bound = "https://bound.example"

        # No bind → DEFAULT_BASE_URL
        respx_mock.post(TOKEN_URL).mock(return_value=httpx2.Response(200, json={"access_token": "t", "expires_in": 60}))
        WorkloadIdentityCredentials(
            identity_token_provider=lambda: "j", federation_rule_id="fdrl_x", organization_id="org"
        )()
        assert str(cast("list[MockRequestCall]", respx_mock.calls)[-1].request.url) == TOKEN_URL

        # bound → bound
        respx_mock.post(f"{bound}{TOKEN_ENDPOINT}").mock(
            return_value=httpx2.Response(200, json={"access_token": "t", "expires_in": 60})
        )
        creds = WorkloadIdentityCredentials(
            identity_token_provider=lambda: "j", federation_rule_id="fdrl_x", organization_id="org"
        )
        creds.bind_base_url(bound)
        creds()
        assert str(cast("list[MockRequestCall]", respx_mock.calls)[-1].request.url) == f"{bound}{TOKEN_ENDPOINT}"

    def test_bind_base_url_http_rejected(self) -> None:
        creds = WorkloadIdentityCredentials(
            identity_token_provider=lambda: "j", federation_rule_id="fdrl_x", organization_id="org"
        )
        with pytest.raises(AnthropicError, match="must use https"):
            creds.bind_base_url("http://evil.example")

    @pytest.mark.respx()
    def test_for_base_url(self, respx_mock: MockRouter) -> None:
        """The first bind (and re-binds to the same host) happen in place; a
        bind to another host yields a separate provider and leaves the
        original's exchange endpoint alone."""
        _mock_token_exchange(respx_mock, BASE_URL, "tok-primary")
        _mock_token_exchange(respx_mock, OTHER_BASE_URL, "tok-other")
        creds = _workload_credentials()
        assert creds.for_base_url(f"{BASE_URL}/") is creds
        assert creds.for_base_url(BASE_URL) is creds
        other = creds.for_base_url(OTHER_BASE_URL)
        assert other is not creds

        assert other().token == "tok-other"
        assert creds().token == "tok-primary"
        # The per-host provider borrows the original's connection pool, so
        # closing it must not take the original down with it.
        other.close()
        assert creds().token == "tok-primary"
        assert [str(r.url) for r in _requests_to(respx_mock, BASE_URL)] == [TOKEN_URL, TOKEN_URL]

    def test_for_base_url_http_rejected(self) -> None:
        creds = _workload_credentials()
        creds.for_base_url(BASE_URL)
        with pytest.raises(AnthropicError, match="must use https"):
            creds.for_base_url("http://evil.example")

    def test_exchange_federation_assertion_http_rejected(self) -> None:
        with pytest.raises(AnthropicError, match="must use https"):
            exchange_federation_assertion(
                assertion="j",
                federation_rule_id="fdrl_x",
                organization_id="org_x",
                base_url="http://example.com",
            )

    @pytest.mark.respx()
    def test_reinvokes_identity_provider(self, respx_mock: MockRouter) -> None:
        respx_mock.post(TOKEN_URL).mock(return_value=httpx2.Response(200, json={"access_token": "t", "expires_in": 60}))
        calls: List[int] = []

        def jwt_provider() -> str:
            calls.append(1)
            return f"jwt-{len(calls)}"

        creds = WorkloadIdentityCredentials(
            identity_token_provider=jwt_provider,
            federation_rule_id="f",
            organization_id="o",
        )
        creds()
        creds()
        assert len(calls) == 2
        bodies = [json.loads(c.request.content) for c in cast("list[MockRequestCall]", respx_mock.calls)]
        assert bodies[0]["assertion"] == "jwt-1"
        assert bodies[1]["assertion"] == "jwt-2"

    @pytest.mark.respx()
    def test_403_raises(self, respx_mock: MockRouter) -> None:
        respx_mock.post(TOKEN_URL).mock(return_value=httpx2.Response(403, json={"error": "assertion rejected"}))
        creds = WorkloadIdentityCredentials(
            identity_token_provider=lambda: "j",
            federation_rule_id="f",
            organization_id="o",
        )
        with pytest.raises(WorkloadIdentityError) as exc_info:
            creds()
        assert exc_info.value.status_code == 403
        assert "assertion rejected" in str(exc_info.value)

    @pytest.mark.respx()
    def test_503_raises(self, respx_mock: MockRouter) -> None:
        respx_mock.post(TOKEN_URL).mock(return_value=httpx2.Response(503, text="overloaded"))
        creds = WorkloadIdentityCredentials(
            identity_token_provider=lambda: "j",
            federation_rule_id="f",
            organization_id="o",
        )
        with pytest.raises(WorkloadIdentityError) as exc_info:
            creds()
        assert exc_info.value.status_code == 503

    @pytest.mark.respx()
    def test_request_id_surfaced_on_error(self, respx_mock: MockRouter) -> None:
        respx_mock.post(TOKEN_URL).mock(
            return_value=httpx2.Response(400, json={"error": "invalid_grant"}, headers={"Request-Id": "req_abc123"})
        )
        creds = WorkloadIdentityCredentials(
            identity_token_provider=lambda: "j",
            federation_rule_id="f",
            organization_id="o",
        )
        with pytest.raises(WorkloadIdentityError) as exc_info:
            creds()
        assert exc_info.value.request_id == "req_abc123"
        assert "[request_id=req_abc123]" in str(exc_info.value)

    @pytest.mark.respx()
    def test_401_without_workspace_id_includes_hint(self, respx_mock: MockRouter) -> None:
        """A failed exchange with no workspace_id should surface all three hint
        parts: the federation-rule lead-in, the multi-workspace fix, and the
        Console auth-events pointer."""
        respx_mock.post(TOKEN_URL).mock(return_value=httpx2.Response(401, json={"error": "unauthorized"}))
        creds = WorkloadIdentityCredentials(
            identity_token_provider=lambda: "j",
            federation_rule_id="f",
            organization_id="o",
        )
        with pytest.raises(WorkloadIdentityError) as exc_info:
            creds()
        message = str(exc_info.value)
        assert "Ensure your federation rule matches your identity token" in message
        assert "ANTHROPIC_WORKSPACE_ID" in message
        assert "scoped to multiple workspaces" in message
        assert "workspace_id" in message
        assert "View your authentication events" in message

    @pytest.mark.respx()
    def test_401_with_workspace_id_set_omits_workspace_hint(self, respx_mock: MockRouter) -> None:
        """When workspace_id is already set the multi-workspace fix is noise,
        but the federation-rule lead-in and Console pointer still apply."""
        respx_mock.post(TOKEN_URL).mock(return_value=httpx2.Response(401, json={"error": "unauthorized"}))
        creds = WorkloadIdentityCredentials(
            identity_token_provider=lambda: "j",
            federation_rule_id="f",
            organization_id="o",
            workspace_id="wrkspc_x",
        )
        with pytest.raises(WorkloadIdentityError) as exc_info:
            creds()
        message = str(exc_info.value)
        assert "Ensure your federation rule matches your identity token" in message
        assert "View your authentication events" in message
        assert "ANTHROPIC_WORKSPACE_ID" not in message
        assert "scoped to multiple workspaces" not in message

    @pytest.mark.respx()
    def test_non_401_omits_hint(self, respx_mock: MockRouter) -> None:
        """The hint is 401-specific; a 5xx or 400 shouldn't suggest a config change."""
        respx_mock.post(TOKEN_URL).mock(return_value=httpx2.Response(500, json={"error": "server_error"}))
        creds = WorkloadIdentityCredentials(
            identity_token_provider=lambda: "j",
            federation_rule_id="f",
            organization_id="o",
        )
        with pytest.raises(WorkloadIdentityError) as exc_info:
            creds()
        message = str(exc_info.value)
        assert "Ensure your federation rule" not in message
        assert "ANTHROPIC_WORKSPACE_ID" not in message
        assert "View your authentication events" not in message

    def test_oversized_assertion_rejected(self) -> None:
        big_jwt = "x" * (16 * 1024 + 1)
        creds = WorkloadIdentityCredentials(
            identity_token_provider=lambda: big_jwt,
            federation_rule_id="f",
            organization_id="o",
        )
        with pytest.raises(WorkloadIdentityError, match="exceeds the 16384-byte limit"):
            creds()

    @pytest.mark.respx()
    def test_non_bearer_token_type_rejected(self, respx_mock: MockRouter) -> None:
        respx_mock.post(TOKEN_URL).mock(
            return_value=httpx2.Response(200, json={"access_token": "t", "expires_in": 60, "token_type": "MAC"})
        )
        creds = WorkloadIdentityCredentials(
            identity_token_provider=lambda: "j",
            federation_rule_id="f",
            organization_id="o",
        )
        with pytest.raises(WorkloadIdentityError, match="unsupported token_type 'MAC'"):
            creds()

    @pytest.mark.respx()
    def test_bearer_token_type_case_insensitive(self, respx_mock: MockRouter) -> None:
        respx_mock.post(TOKEN_URL).mock(
            return_value=httpx2.Response(200, json={"access_token": "t", "expires_in": 60, "token_type": "bearer"})
        )
        creds = WorkloadIdentityCredentials(
            identity_token_provider=lambda: "j",
            federation_rule_id="f",
            organization_id="o",
        )
        assert creds().token == "t"

    @pytest.mark.respx()
    def test_oversized_response_body_rejected(self, respx_mock: MockRouter) -> None:
        respx_mock.post(TOKEN_URL).mock(return_value=httpx2.Response(200, content=b"x" * ((1 << 20) + 1)))
        creds = WorkloadIdentityCredentials(
            identity_token_provider=lambda: "j",
            federation_rule_id="f",
            organization_id="o",
        )
        with pytest.raises(WorkloadIdentityError, match="response body exceeds"):
            creds()


# --------------------------------------------------------------------------- #
# Profile env-var fill + identity_token validation
# --------------------------------------------------------------------------- #


class TestProfileEnvFill:
    """Profile fields left empty are filled from ANTHROPIC_* env vars,
    matching Go's `fillMissingFromEnv` precedence (file wins, env fills gaps)."""

    @pytest.fixture(autouse=True)
    def _isolate(self, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path) -> None:
        for var in _ALL_ENV:
            monkeypatch.delenv(var, raising=False)
        monkeypatch.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path))

    def test_env_fills_missing_organization_id(self, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ANTHROPIC_ORGANIZATION_ID", "org_from_env")
        monkeypatch.setenv("ANTHROPIC_IDENTITY_TOKEN_FILE", str(tmp_path / "tok"))
        (tmp_path / "tok").write_text("jwt")
        # Profile omits organization_id; env supplies it.
        _write_profile(
            tmp_path,
            "default",
            config={
                "authentication": {
                    "type": "oidc_federation",
                    "federation_rule_id": "fdrl_01abc",
                }
            },
        )
        provider = CredentialsFile()
        # Trigger _load_config via the workload-build path.
        delegate = provider._build_workload_delegate(provider._auth_block())  # pyright: ignore[reportPrivateUsage]
        assert delegate._organization_id == "org_from_env"  # pyright: ignore[reportPrivateUsage]

    def test_profile_value_wins_over_env(self, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ANTHROPIC_ORGANIZATION_ID", "org_from_env")
        monkeypatch.setenv("ANTHROPIC_WORKSPACE_ID", "wrkspc_env")
        monkeypatch.setenv("ANTHROPIC_IDENTITY_TOKEN_FILE", str(tmp_path / "tok"))
        (tmp_path / "tok").write_text("jwt")
        _write_profile(
            tmp_path,
            "default",
            config={
                "organization_id": "org_from_file",
                "workspace_id": "wrkspc_file",
                "authentication": {
                    "type": "oidc_federation",
                    "federation_rule_id": "fdrl_01abc",
                },
            },
        )
        provider = CredentialsFile()
        delegate = provider._build_workload_delegate(provider._auth_block())  # pyright: ignore[reportPrivateUsage]
        assert delegate._organization_id == "org_from_file"  # pyright: ignore[reportPrivateUsage]
        assert delegate._workspace_id == "wrkspc_file"  # pyright: ignore[reportPrivateUsage]

    def test_env_fills_missing_workspace_id(self, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ANTHROPIC_ORGANIZATION_ID", "org_x")
        monkeypatch.setenv("ANTHROPIC_WORKSPACE_ID", "wrkspc_from_env")
        monkeypatch.setenv("ANTHROPIC_IDENTITY_TOKEN_FILE", str(tmp_path / "tok"))
        (tmp_path / "tok").write_text("jwt")
        _write_profile(
            tmp_path,
            "default",
            config={
                "authentication": {
                    "type": "oidc_federation",
                    "federation_rule_id": "fdrl_01abc",
                }
            },
        )
        provider = CredentialsFile()
        delegate = provider._build_workload_delegate(provider._auth_block())  # pyright: ignore[reportPrivateUsage]
        assert delegate._workspace_id == "wrkspc_from_env"  # pyright: ignore[reportPrivateUsage]

    def test_env_workspace_id_fills_user_oauth(self, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """`ANTHROPIC_WORKSPACE_ID` fills `workspace_id` uniformly across
        profile types — not just federation. This pins the precedence model:
        ctor override > env var > profile, regardless of `auth.type`. For
        `user_oauth` the filled value surfaces as the `anthropic-workspace-id`
        request header (federation routes it into the exchange body instead)."""
        monkeypatch.setenv("ANTHROPIC_WORKSPACE_ID", "wrkspc_env")
        creds_path = tmp_path / "creds.json"
        creds_path.write_text(json.dumps({"type": "oauth_token", "access_token": "tok", "expires_at": None}))
        _write_profile(
            tmp_path,
            "default",
            config={
                "authentication": {
                    "type": "user_oauth",
                    "client_id": "cid",
                    "credentials_path": str(creds_path),
                }
            },
        )
        provider = CredentialsFile()
        assert provider.extra_headers() == {"anthropic-workspace-id": "wrkspc_env"}


class TestIdentityTokenValidation:
    """identity_token.source 'file' with empty path is a config bug,
    not an env-var fallback signal."""

    @pytest.fixture(autouse=True)
    def _isolate(self, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path) -> None:
        for var in _ALL_ENV:
            monkeypatch.delenv(var, raising=False)
        monkeypatch.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path))

    def test_empty_path_raises(self, tmp_path: pathlib.Path) -> None:
        _write_profile(
            tmp_path,
            "default",
            config={
                "organization_id": "org",
                "authentication": {
                    "type": "oidc_federation",
                    "federation_rule_id": "fdrl_01abc",
                    "identity_token": {"source": "file", "path": ""},
                },
            },
        )
        provider = CredentialsFile()
        with pytest.raises(AnthropicError, match="non-empty path"):
            provider._build_workload_delegate(provider._auth_block())  # pyright: ignore[reportPrivateUsage]


# --------------------------------------------------------------------------- #
# TokenCache
# --------------------------------------------------------------------------- #


class FakeClock:
    def __init__(self, now: float = 1000.0) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


class CountingProvider:
    def __init__(self, tokens: List[AccessToken]) -> None:
        self.tokens = tokens
        self.calls = 0

    def __call__(self, *, force_refresh: bool = False) -> AccessToken:  # noqa: ARG002
        self.calls += 1
        return self.tokens[min(self.calls - 1, len(self.tokens) - 1)]


class TestTokenCache:
    def test_first_call_fetches(self) -> None:
        provider = CountingProvider([AccessToken("a", expires_at=2000)])
        cache = TokenCache(provider, time_source=FakeClock(1000))
        assert cache.get_token() == "a"
        assert provider.calls == 1

    def test_provider_must_return_an_access_token(self) -> None:
        calls: List[int] = []

        def provider(*, force_refresh: bool = False) -> Any:  # noqa: ARG001
            calls.append(1)
            return "sk-a-raw-string"

        with pytest.raises(AnthropicError, match="returned str instead of an AccessToken"):
            TokenCache(provider).get_token()
        assert calls == [1]

    def test_sync_callable_returning_a_coroutine_is_rejected(self) -> None:
        """The coroutine is closed, so nothing warns that it was never awaited."""
        coroutines: List[Any] = []

        async def fetch() -> AccessToken:
            return AccessToken("t")

        def provider(*, force_refresh: bool = False) -> Any:  # noqa: ARG001
            coroutines.append(fetch())
            return coroutines[-1]

        with pytest.raises(AnthropicError, match="returned a coroutine .* pass the `async def` function itself"):
            TokenCache(provider).get_token()
        assert coroutines[0].cr_frame is None, "the coroutine should have been closed"

    def test_get_token_rejects_async_provider(self) -> None:
        async def provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            return AccessToken("t")

        with pytest.raises(RuntimeError, match="async_get_token"):
            TokenCache(provider).get_token()

    def test_no_expiry_never_refreshes(self) -> None:
        provider = CountingProvider([AccessToken("a", expires_at=None)])
        clock = FakeClock(1000)
        cache = TokenCache(provider, time_source=clock)
        cache.get_token()
        clock.now = 999999
        cache.get_token()
        cache.get_token()
        assert provider.calls == 1

    def test_fresh_token_not_refetched(self) -> None:
        clock = FakeClock(1000)
        provider = CountingProvider([AccessToken("a", expires_at=1000 + 600)])
        cache = TokenCache(provider, time_source=clock)
        cache.get_token()
        cache.get_token()
        cache.get_token()
        assert provider.calls == 1

    def test_advisory_refresh_success(self) -> None:
        clock = FakeClock(1000)
        provider = CountingProvider([AccessToken("a", expires_at=1000 + 600), AccessToken("b", expires_at=1000 + 1200)])
        cache = TokenCache(provider, time_source=clock)
        assert cache.get_token() == "a"
        clock.now = 1000 + 600 - 60  # 60s remaining: advisory window (30 < 60 < 120)
        assert cache.get_token() == "b"
        assert provider.calls == 2

    def test_advisory_refresh_failure_serves_stale(self, caplog: pytest.LogCaptureFixture) -> None:
        clock = FakeClock(1000)
        first = AccessToken("a", expires_at=1000 + 600)

        class P:
            calls = 0

            def __call__(self, *, force_refresh: bool = False) -> AccessToken:  # noqa: ARG002
                self.calls += 1
                if self.calls == 1:
                    return first
                raise WorkloadIdentityError("backend down")

        provider = P()
        cache = TokenCache(provider, time_source=clock)
        assert cache.get_token() == "a"
        clock.now = 1000 + 600 - 60  # advisory window
        with caplog.at_level(logging.WARNING):
            assert cache.get_token() == "a"  # stale served
        assert any("Advisory token refresh failed (60s remaining)" in r.getMessage() for r in caplog.records)
        assert provider.calls == 2

    def test_mandatory_refresh_failure_raises(self) -> None:
        clock = FakeClock(1000)
        first = AccessToken("a", expires_at=1000 + 600)

        class P:
            calls = 0

            def __call__(self, *, force_refresh: bool = False) -> AccessToken:  # noqa: ARG002
                self.calls += 1
                if self.calls == 1:
                    return first
                raise WorkloadIdentityError("backend down")

        provider = P()
        cache = TokenCache(provider, time_source=clock)
        cache.get_token()
        clock.now = 1000 + 600 - 10  # 10s remaining: mandatory window
        with pytest.raises(WorkloadIdentityError, match="backend down"):
            cache.get_token()

    def test_expired_is_mandatory(self) -> None:
        clock = FakeClock(1000)
        provider = CountingProvider([AccessToken("a", expires_at=1000 + 600), AccessToken("b", expires_at=1000 + 1200)])
        cache = TokenCache(provider, time_source=clock)
        cache.get_token()
        clock.now = 1000 + 700  # already expired
        assert cache.get_token() == "b"
        assert provider.calls == 2

    def test_invalidate(self) -> None:
        provider = CountingProvider([AccessToken("a", None), AccessToken("b", None)])
        cache = TokenCache(provider)
        assert cache.get_token() == "a"
        assert cache.get_token() == "a"
        assert provider.calls == 1
        cache.invalidate()
        assert cache.get_token() == "b"
        assert provider.calls == 2

    def test_retries_once_on_401_from_token_endpoint(self) -> None:
        """If the provider raises a 401 WorkloadIdentityError, the cache retries once."""

        class Provider401ThenSuccess:
            calls = 0

            def __call__(self, *, force_refresh: bool = False) -> AccessToken:  # noqa: ARG002
                self.calls += 1
                if self.calls == 1:
                    raise WorkloadIdentityError("token exchange failed", status_code=401, body="unauthorized")
                return AccessToken("fresh", expires_at=None)

        provider = Provider401ThenSuccess()
        cache = TokenCache(provider)
        assert cache.get_token() == "fresh"
        assert provider.calls == 2

    def test_no_retry_on_non_401_error(self) -> None:
        """Non-401 errors from the provider are not retried."""

        class Provider400:
            calls = 0

            def __call__(self, *, force_refresh: bool = False) -> AccessToken:  # noqa: ARG002
                self.calls += 1
                raise WorkloadIdentityError("bad request", status_code=400, body="invalid")

        provider = Provider400()
        cache = TokenCache(provider)
        with pytest.raises(WorkloadIdentityError, match="bad request"):
            cache.get_token()
        assert provider.calls == 1

    def test_retry_on_401_still_fails_raises(self) -> None:
        """If both attempts return 401, the second error propagates."""

        class AlwaysFails401:
            calls = 0

            def __call__(self, *, force_refresh: bool = False) -> AccessToken:  # noqa: ARG002
                self.calls += 1
                raise WorkloadIdentityError("still unauthorized", status_code=401, body="unauthorized")

        provider = AlwaysFails401()
        cache = TokenCache(provider)
        with pytest.raises(WorkloadIdentityError, match="still unauthorized"):
            cache.get_token()
        assert provider.calls == 2

    def test_concurrent_mandatory_refresh_single_flight(self) -> None:
        """N concurrent callers in the mandatory (expired) window trigger
        exactly one provider call — waiters block on the leader's event."""
        import threading as _threading

        provider_calls: List[int] = []
        barrier = _threading.Barrier(8)

        def slow_provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            provider_calls.append(1)
            # Hold the refresh long enough for the other threads to queue up.
            time.sleep(0.1)
            return AccessToken(token="fresh", expires_at=None)

        cache = TokenCache(slow_provider)
        results: List[str] = []
        lock = _threading.Lock()

        def worker() -> None:
            barrier.wait()
            tok = cache.get_token()
            with lock:
                results.append(tok)

        threads = [_threading.Thread(target=worker) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(provider_calls) == 1
        assert results == ["fresh"] * 8

    @pytest.mark.parametrize("expires_at", [1, 1000 - 5], ids=["epoch-plus-one", "just-expired"])
    def test_expired_but_nonzero_expiry_keeps_single_flight(self, expires_at: int) -> None:
        """Only exactly `expires_at=0` opts out of single-flight; any other past value is an expired token."""
        calls = itertools.count(1)
        release = threading.Event()

        def provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            n = next(calls)
            if n == 2:
                assert release.wait(5)
            return AccessToken(f"tok-{n}", expires_at=expires_at if n < 3 else None)

        cache = TokenCache(provider, time_source=FakeClock(1000))
        assert cache.get_token() == "tok-1"
        tokens: List[str] = []
        threads = [threading.Thread(target=lambda: tokens.append(cache.get_token())) for _ in range(3)]
        for t in threads:
            t.start()
        release.set()
        for t in threads:
            t.join(timeout=5)
            assert not t.is_alive(), "get_token() deadlocked"
        # One caller at a time: tok-2 is expired too, so the next leader fetches tok-3, which is then cached.
        assert sorted(tokens) == ["tok-2", "tok-3", "tok-3"]

    def test_zero_expiry_token_is_not_reused(self) -> None:
        """A token with `expires_at=0` is not reused, so the provider is called again until it returns a later expiry."""
        clock = FakeClock(1000)
        provider = CountingProvider(
            [AccessToken("a", expires_at=0), AccessToken("b", expires_at=0), AccessToken("c", expires_at=1000 + 600)]
        )
        cache = TokenCache(provider, time_source=clock)
        assert [cache.get_token() for _ in range(4)] == ["a", "b", "c", "c"]
        assert provider.calls == 3

    def test_zero_expiry_tokens_are_fetched_concurrently(self) -> None:
        """Callers don't queue behind each other for a token that can't be shared."""
        import threading as _threading

        calls = itertools.count(1)
        all_three_fetching = _threading.Barrier(3, timeout=2)  # breaks if the callers queued

        def provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            n = next(calls)
            if n > 1:
                all_three_fetching.wait()
            return AccessToken(f"tok-{n}", expires_at=0)

        cache = TokenCache(provider)
        assert cache.get_token() == "tok-1"
        tokens: List[str] = []
        threads = [_threading.Thread(target=lambda: tokens.append(cache.get_token())) for _ in range(3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=5)
            assert not t.is_alive(), "get_token() deadlocked"
        assert sorted(tokens) == ["tok-2", "tok-3", "tok-4"]

    def test_advisory_caller_skips_when_refresh_in_flight(self) -> None:
        """A caller in the advisory window does NOT start a second refresh and
        does NOT wait on a running one — it just returns the cached token."""
        import threading as _threading

        clock = FakeClock(1000)
        tokens = [AccessToken("a", expires_at=1000 + 600), AccessToken("b", expires_at=1000 + 1800)]
        provider_calls: List[int] = []
        refresh_started = _threading.Event()
        release_refresh = _threading.Event()

        def provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            provider_calls.append(1)
            refresh_started.set()
            release_refresh.wait(timeout=2)
            return tokens[len(provider_calls) - 1]

        cache = TokenCache(provider, time_source=clock)
        # Prime the cache with token 'a'.
        assert cache.get_token() == "a"

        # Move into the advisory window and kick off a refresh on a background
        # thread. It will block in the provider until we release it.
        clock.now = 1000 + 600 - 60
        leader = _threading.Thread(target=cache.get_token)
        leader.start()
        assert refresh_started.wait(timeout=2)

        # A second caller in the advisory window should see the in-flight
        # refresh and return the cached token immediately — without waiting.
        t0 = time.monotonic()
        observed = cache.get_token()
        elapsed = time.monotonic() - t0
        assert observed == "a"
        assert elapsed < 0.1, f"advisory caller waited for leader ({elapsed:.3f}s)"

        release_refresh.set()
        leader.join()
        # Two provider calls total: the priming call + the leader's advisory
        # refresh. The bystander did NOT call the provider.
        assert len(provider_calls) == 2

    def test_invalidate_forces_provider_refresh(self) -> None:
        """After invalidate(), the next provider call receives
        force_refresh=True so providers with on-disk caches bypass their
        freshness short-circuit. Without this, a 401 retry would re-read
        the same expired token from disk and serve it again."""
        force_seen: List[bool] = []
        tokens = iter([AccessToken("a", expires_at=None), AccessToken("b", expires_at=None)])

        def provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            force_seen.append(force_refresh)
            return next(tokens)

        cache = TokenCache(provider)
        assert cache.get_token() == "a"
        cache.invalidate()
        assert cache.get_token() == "b"
        assert force_seen == [False, True], "force_refresh must be True on the post-invalidate call"

    def test_zero_arg_provider_backward_compat(self) -> None:
        """Providers from before the force_refresh kwarg was added (the old
        `Callable[[], AccessToken]` shape) must still work — their signature
        has no `force_refresh`, so they are called without it."""
        calls: List[int] = []

        def legacy_provider() -> AccessToken:
            calls.append(1)
            return AccessToken("legacy", expires_at=None)

        cache = TokenCache(legacy_provider)  # type: ignore[arg-type]
        assert cache.get_token() == "legacy"
        # invalidate() sets _next_force; the provider is still called with no arguments.
        cache.invalidate()
        assert cache.get_token() == "legacy"
        assert len(calls) == 2

    @pytest.mark.skipif(sys.version_info < (3, 14), reason="annotations are evaluated lazily from Python 3.14")
    @pytest.mark.parametrize(
        ("signature", "expected"),
        [("*, force_refresh: bool = False, context: OnlyForTypeCheckers = None", [False, True]), ("", [None, None])],
        ids=["force_refresh", "zero-arg"],
    )
    def test_provider_annotated_with_an_undefined_name(self, signature: str, expected: List[object]) -> None:
        """Reading the signature must not evaluate annotations that only resolve for type checkers."""
        force_seen: List[object] = []
        namespace: Dict[str, Any] = {"AccessToken": AccessToken, "force_seen": force_seen}
        source = f"""
def provider({signature}) -> OnlyForTypeCheckers:
    force_seen.append(locals().get("force_refresh"))
    return AccessToken("t")
"""
        # dont_inherit: this module's `from __future__ import annotations` would turn the annotations into strings.
        exec(compile(source, "<provider>", "exec", dont_inherit=True), namespace)

        cache = TokenCache(namespace["provider"])
        cache.get_token()
        cache.invalidate()
        cache.get_token()
        assert force_seen == expected

    def test_var_keyword_provider_receives_force_refresh(self) -> None:
        force_seen: List[object] = []

        def provider(**kwargs: object) -> AccessToken:
            force_seen.append(kwargs.get("force_refresh"))
            return AccessToken("t")

        cache = TokenCache(provider)
        cache.get_token()
        cache.invalidate()
        cache.get_token()
        assert force_seen == [False, True]

    def test_next_force_preserved_on_provider_failure(self) -> None:
        """If invalidate() set the force flag and the provider then raises,
        the flag must NOT be consumed — a subsequent retry must still see
        force_refresh=True. Otherwise the retry serves the stale disk token
        force_refresh exists to bypass."""
        force_seen: List[bool] = []
        attempts = iter([RuntimeError("transient"), AccessToken("ok", expires_at=None)])

        def provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            force_seen.append(force_refresh)
            v = next(attempts)
            if isinstance(v, BaseException):
                raise v
            return v

        cache = TokenCache(provider)
        cache.invalidate()
        with pytest.raises(RuntimeError):
            cache.get_token()
        # Retry: force flag must still be set.
        assert cache.get_token() == "ok"
        assert force_seen == [True, True], "force flag must survive provider failure"

    def test_next_force_preserved_when_provider_returns_non_token(self) -> None:
        """A rejected provider return does not consume the force flag set by invalidate()."""
        force_seen: List[bool] = []
        results = iter([AccessToken("a", expires_at=None), None, AccessToken("b", expires_at=None)])

        def provider(*, force_refresh: bool = False) -> AccessToken:
            force_seen.append(force_refresh)
            return cast(AccessToken, next(results))

        cache = TokenCache(provider)
        assert cache.get_token() == "a"
        cache.invalidate()
        with pytest.raises(AnthropicError, match="credentials provider returned"):
            cache.get_token()
        assert cache.get_token() == "b"
        assert force_seen == [False, True, True]

    def test_per_request_mode_still_forces_after_invalidate(self) -> None:
        """invalidate() still makes the next call pass `force_refresh=True` when nothing is cached."""
        force_seen: List[bool] = []

        def provider(*, force_refresh: bool = False) -> AccessToken:
            force_seen.append(force_refresh)
            return AccessToken(f"tok-{len(force_seen)}", expires_at=0)

        cache = TokenCache(provider)
        cache.get_token()
        cache.get_token()
        cache.invalidate()
        cache.get_token()
        cache.get_token()
        assert force_seen == [False, False, True, False]

    def test_concurrent_invalidate_survives_non_forced_call(self) -> None:
        """An invalidate() that lands during a non-forced call still forces the next call."""
        force_seen: List[bool] = []

        def provider(*, force_refresh: bool = False) -> AccessToken:
            force_seen.append(force_refresh)
            if len(force_seen) == 2:
                cache.invalidate()  # simulates another request's 401 arriving now
            return AccessToken(f"tok-{len(force_seen)}", expires_at=0)

        cache = TokenCache(provider)
        cache.get_token()  # switch to per-request mode
        cache.get_token()
        cache.get_token()
        assert force_seen == [False, False, True]

    def test_unforced_result_is_not_cached_after_a_concurrent_invalidate(self) -> None:
        """The token may be the one the API just rejected, so it serves this request only."""
        force_seen: List[bool] = []

        def provider(*, force_refresh: bool = False) -> AccessToken:
            force_seen.append(force_refresh)
            if len(force_seen) == 1:
                cache.invalidate()  # simulates another request's 401 arriving now
            return AccessToken(f"tok-{len(force_seen)}")

        cache = TokenCache(provider)
        assert cache.get_token() == "tok-1"
        assert cache.get_token() == "tok-2"
        assert cache.get_token() == "tok-2"
        assert force_seen == [False, True]

    def test_late_per_request_result_does_not_replace_cached_expiring_token(self) -> None:
        import threading as _threading

        clock = FakeClock(1000)
        force_seen: List[bool] = []
        p_in, p_release = _threading.Event(), _threading.Event()

        def provider(*, force_refresh: bool = False) -> AccessToken:
            force_seen.append(force_refresh)
            if _threading.current_thread().name == "P":
                p_in.set()
                assert p_release.wait(5)
                return AccessToken("tok-late", expires_at=0)
            if force_refresh:
                return AccessToken("tok-forced", expires_at=1000 + 3600)
            return AccessToken(f"tok-{len(force_seen)}", expires_at=0)

        cache = TokenCache(provider, time_source=clock)
        assert cache.get_token() == "tok-1"  # per-request mode
        late: List[str] = []
        p = _threading.Thread(target=lambda: late.append(cache.get_token()), name="P", daemon=True)
        p.start()
        assert p_in.wait(5)
        cache.invalidate()
        assert cache.get_token() == "tok-forced"  # cached with a real expiry
        p_release.set()
        p.join(5)
        assert not p.is_alive(), "the late caller deadlocked"
        assert late == ["tok-late"]  # the late caller still uses its own token for its request
        assert cache.get_token() == "tok-forced"  # served from cache, no provider call
        assert force_seen == [False, False, True]

    def test_advisory_refresh_backoff_after_failure(self) -> None:
        """After an advisory refresh failure, subsequent advisory
        callers within ADVISORY_REFRESH_BACKOFF_SECONDS reuse the cached
        token instead of re-attempting the provider — preventing an
        outage during the advisory window from being hammered at request rate."""
        from anthropic.lib.credentials._workload import WorkloadIdentityError as _WIE

        clock = FakeClock(1000)
        provider_calls: List[int] = []

        def provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            provider_calls.append(1)
            if len(provider_calls) == 1:
                return AccessToken("a", expires_at=1000 + 600)
            raise _WIE("token endpoint down", status_code=503)

        cache = TokenCache(provider, time_source=clock)
        assert cache.get_token() == "a"
        # Step into the advisory window.
        clock.now = 1000 + 600 - 60
        # First advisory call: fires the provider, fails, serves cached.
        assert cache.get_token() == "a"
        assert len(provider_calls) == 2

        # Second advisory call within backoff window: must reuse cached
        # WITHOUT calling the provider.
        clock.now += 3
        assert cache.get_token() == "a"
        assert len(provider_calls) == 2, "provider must not be retried within backoff window"

        # After the backoff window, the next advisory call retries.
        clock.now += 3  # total +6 since failure, > 5s backoff
        assert cache.get_token() == "a"  # still serves cached after retry fails
        assert len(provider_calls) == 3, "provider must be retried after backoff window"


# --------------------------------------------------------------------------- #
# default_credentials chain
# --------------------------------------------------------------------------- #


@pytest.mark.usefixtures("no_default_creds_file")
class TestDefaultCredentials:
    def test_api_key_returns_none(self, clean_env: pytest.MonkeyPatch) -> None:
        clean_env.setenv("ANTHROPIC_API_KEY", "sk-ant-api-key")
        assert default_credentials() is None

    def test_auth_token_returns_static(self, clean_env: pytest.MonkeyPatch) -> None:
        clean_env.setenv("ANTHROPIC_AUTH_TOKEN", "bearer-tok")
        result = default_credentials()
        assert result is not None
        assert isinstance(result.provider, StaticToken)
        assert result.provider().token == "bearer-tok"

    def test_config_dir_env_triggers_tier1(self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path) -> None:
        """ANTHROPIC_CONFIG_DIR set → the active profile is looked up in that directory."""
        # Re-point _config_dir at tmp_path (the no_default_creds_file fixture
        # already patched it to an empty dir; override that here).
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        clean_env.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path))
        _write_profile(tmp_path, "default", {"type": "external"}, {"access_token": "from-file"})
        result = default_credentials()
        assert result is not None
        assert isinstance(result.provider, CredentialsFile)
        assert result.provider().token == "from-file"

    def test_profile_env_triggers_tier1(self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path) -> None:
        """ANTHROPIC_PROFILE set → tier 1 fires."""
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        clean_env.setenv("ANTHROPIC_PROFILE", "work")
        _write_profile(tmp_path, "work", {"type": "external"}, {"access_token": "from-work"})
        result = default_credentials()
        assert result is not None
        assert isinstance(result.provider, CredentialsFile)
        assert result.provider().token == "from-work"

    def test_default_dir_with_configs_triggers_tier1(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        """No env vars but configs/ has files → tier 1 fires via _has_any_config()."""
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        _write_profile(tmp_path, "default", {"type": "external"}, {"access_token": "from-default"})
        result = default_credentials()
        assert result is not None
        assert isinstance(result.provider, CredentialsFile)

    def test_workload_identity_tier(self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path) -> None:
        f = tmp_path / "jwt"
        f.write_text("ext-jwt")
        clean_env.setenv("ANTHROPIC_IDENTITY_TOKEN_FILE", str(f))
        clean_env.setenv("ANTHROPIC_FEDERATION_RULE_ID", "fdrl_01abc")
        clean_env.setenv("ANTHROPIC_ORGANIZATION_ID", "org-uuid")
        result = default_credentials()
        assert result is not None
        assert isinstance(result.provider, WorkloadIdentityCredentials)

    def test_workload_identity_literal_token(self, clean_env: pytest.MonkeyPatch) -> None:
        clean_env.setenv("ANTHROPIC_IDENTITY_TOKEN", "literal-jwt")
        clean_env.setenv("ANTHROPIC_FEDERATION_RULE_ID", "fdrl_01abc")
        clean_env.setenv("ANTHROPIC_ORGANIZATION_ID", "org-uuid")
        result = default_credentials()
        assert result is not None
        assert isinstance(result.provider, WorkloadIdentityCredentials)

    def test_workload_identity_scope_env(self, clean_env: pytest.MonkeyPatch) -> None:
        clean_env.setenv("ANTHROPIC_IDENTITY_TOKEN", "literal-jwt")
        clean_env.setenv("ANTHROPIC_FEDERATION_RULE_ID", "fdrl_01abc")
        clean_env.setenv("ANTHROPIC_ORGANIZATION_ID", "org-uuid")
        clean_env.setenv("ANTHROPIC_SCOPE", "api:read api:write")
        result = default_credentials()
        assert result is not None
        assert isinstance(result.provider, WorkloadIdentityCredentials)
        assert result.provider.scope == "api:read api:write"

    def test_workload_identity_workspace_id_env(self, clean_env: pytest.MonkeyPatch) -> None:
        clean_env.setenv("ANTHROPIC_IDENTITY_TOKEN", "literal-jwt")
        clean_env.setenv("ANTHROPIC_FEDERATION_RULE_ID", "fdrl_01abc")
        clean_env.setenv("ANTHROPIC_ORGANIZATION_ID", "org-uuid")
        clean_env.setenv("ANTHROPIC_WORKSPACE_ID", "wrkspc_01abc")
        result = default_credentials()
        assert result is not None
        provider = result.provider
        assert isinstance(provider, WorkloadIdentityCredentials)
        assert provider._workspace_id == "wrkspc_01abc"  # pyright: ignore[reportPrivateUsage]

    @pytest.mark.respx()
    def test_workload_identity_workspace_id_env_empty_treated_unset(
        self, clean_env: pytest.MonkeyPatch, respx_mock: MockRouter
    ) -> None:
        """`ANTHROPIC_WORKSPACE_ID=""` (a defaulted-but-empty CI variable) is
        treated as unset — never put `"workspace_id": ""` on the wire."""
        clean_env.setenv("ANTHROPIC_IDENTITY_TOKEN", "literal-jwt")
        clean_env.setenv("ANTHROPIC_FEDERATION_RULE_ID", "fdrl_01abc")
        clean_env.setenv("ANTHROPIC_ORGANIZATION_ID", "org-uuid")
        clean_env.setenv("ANTHROPIC_WORKSPACE_ID", "")
        respx_mock.post(TOKEN_URL).mock(return_value=httpx2.Response(200, json={"access_token": "t", "expires_in": 60}))
        result = default_credentials()
        assert result is not None
        provider = result.provider
        assert isinstance(provider, WorkloadIdentityCredentials)
        assert provider._workspace_id is None  # pyright: ignore[reportPrivateUsage]
        provider()
        body = json.loads(cast("list[MockRequestCall]", respx_mock.calls)[0].request.content)
        assert "workspace_id" not in body

    def test_workload_identity_literal_token_reads_fresh(self, clean_env: pytest.MonkeyPatch) -> None:
        """Fix 4: ANTHROPIC_IDENTITY_TOKEN must be re-read on every provider
        invocation, not captured into a closure at chain-construction time."""
        clean_env.setenv("ANTHROPIC_IDENTITY_TOKEN", "jwt-v1")
        clean_env.setenv("ANTHROPIC_FEDERATION_RULE_ID", "fdrl_01abc")
        clean_env.setenv("ANTHROPIC_ORGANIZATION_ID", "org-uuid")
        result = default_credentials()
        assert result is not None
        provider = result.provider
        assert isinstance(provider, WorkloadIdentityCredentials)
        assert provider._identity_token_provider() == "jwt-v1"  # pyright: ignore[reportPrivateUsage]

        clean_env.setenv("ANTHROPIC_IDENTITY_TOKEN", "jwt-v2")
        assert provider._identity_token_provider() == "jwt-v2"  # pyright: ignore[reportPrivateUsage]

    def test_workload_identity_requires_all_three(self, clean_env: pytest.MonkeyPatch) -> None:
        # only two of three set
        clean_env.setenv("ANTHROPIC_IDENTITY_TOKEN", "literal-jwt")
        clean_env.setenv("ANTHROPIC_FEDERATION_RULE_ID", "fdrl_01abc")
        assert default_credentials() is None

    def test_env_federation_beats_fallback_on_disk_profile(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        """Step 4 (env federation trio) sits above step 5 (fallback on-disk
        profile) in the precedence spec: a machine with WIF env vars wired
        up must use WIF even if a leftover `default` profile exists on
        disk. A user who wants the on-disk profile must set
        `ANTHROPIC_PROFILE` explicitly (step 3), which would win.
        """
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        _write_profile(tmp_path, "default", {"type": "external"}, {"access_token": "from-on-disk-profile"})
        clean_env.setenv("ANTHROPIC_IDENTITY_TOKEN", "literal-jwt")
        clean_env.setenv("ANTHROPIC_FEDERATION_RULE_ID", "fdrl_01abc")
        clean_env.setenv("ANTHROPIC_ORGANIZATION_ID", "00000000-0000-0000-0000-000000000000")
        result = default_credentials()
        assert result is not None
        assert isinstance(result.provider, WorkloadIdentityCredentials)

    def test_env_federation_beats_active_config_pointer(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        """The profile that `active_config` points at is step 5, like `default`."""
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        (tmp_path / "active_config").write_text("prod")
        _write_profile(tmp_path, "prod", {"type": "external"}, {"access_token": "from-prod"})
        clean_env.setenv("ANTHROPIC_IDENTITY_TOKEN", "literal-jwt")
        clean_env.setenv("ANTHROPIC_FEDERATION_RULE_ID", "fdrl_01abc")
        clean_env.setenv("ANTHROPIC_ORGANIZATION_ID", "00000000-0000-0000-0000-000000000000")
        result = default_credentials()
        assert result is not None
        assert isinstance(result.provider, WorkloadIdentityCredentials)

    def test_empty_identity_token_does_not_beat_active_profile(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        (tmp_path / "active_config").write_text("prod")
        _write_profile(tmp_path, "prod", {"type": "external"}, {"access_token": "from-prod"})
        clean_env.setenv("ANTHROPIC_IDENTITY_TOKEN", "")
        clean_env.setenv("ANTHROPIC_FEDERATION_RULE_ID", "fdrl_01abc")
        clean_env.setenv("ANTHROPIC_ORGANIZATION_ID", "00000000-0000-0000-0000-000000000000")
        result = default_credentials()
        assert result is not None
        assert isinstance(result.provider, CredentialsFile)

    def test_env_federation_beats_profile_in_config_dir_env(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        """`ANTHROPIC_CONFIG_DIR` says where profiles are looked up. It selects none."""
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        clean_env.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path))
        _write_profile(tmp_path, "default", {"type": "external"}, {"access_token": "from-on-disk-profile"})
        clean_env.setenv("ANTHROPIC_IDENTITY_TOKEN", "literal-jwt")
        clean_env.setenv("ANTHROPIC_FEDERATION_RULE_ID", "fdrl_01abc")
        clean_env.setenv("ANTHROPIC_ORGANIZATION_ID", "00000000-0000-0000-0000-000000000000")
        result = default_credentials()
        assert result is not None
        assert isinstance(result.provider, WorkloadIdentityCredentials)

    def test_env_federation_does_not_read_broken_profile_in_config_dir_env(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        clean_env.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path))
        (tmp_path / "configs").mkdir()
        (tmp_path / "configs" / "default.json").write_text("this is not JSON")
        clean_env.setenv("ANTHROPIC_IDENTITY_TOKEN", "literal-jwt")
        clean_env.setenv("ANTHROPIC_FEDERATION_RULE_ID", "fdrl_01abc")
        clean_env.setenv("ANTHROPIC_ORGANIZATION_ID", "00000000-0000-0000-0000-000000000000")
        result = default_credentials()
        assert result is not None
        assert isinstance(result.provider, WorkloadIdentityCredentials)

    def test_config_dir_env_propagates_error(self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path) -> None:
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        clean_env.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path))
        (tmp_path / "configs").mkdir()
        (tmp_path / "configs" / "default.json").write_text("this is not JSON")
        (tmp_path / "configs" / "default.json").chmod(0o644)
        with pytest.raises(AnthropicError, match="not valid JSON"):
            default_credentials()

    def test_auto_discovered_profile_error_is_silent_fallthrough(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        (tmp_path / "configs").mkdir()
        (tmp_path / "configs" / "default.json").write_text("this is not JSON")
        (tmp_path / "configs" / "default.json").chmod(0o644)
        assert default_credentials() is None

    def test_explicit_profile_beats_env_federation(self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path) -> None:
        """Step 3 (ANTHROPIC_PROFILE) sits above step 4 (env federation).
        An explicit profile selection wins over a federation-configured
        environment.
        """
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        _write_profile(tmp_path, "dev", {"type": "external"}, {"access_token": "from-dev-profile"})
        clean_env.setenv("ANTHROPIC_PROFILE", "dev")
        clean_env.setenv("ANTHROPIC_IDENTITY_TOKEN", "literal-jwt")
        clean_env.setenv("ANTHROPIC_FEDERATION_RULE_ID", "fdrl_01abc")
        clean_env.setenv("ANTHROPIC_ORGANIZATION_ID", "00000000-0000-0000-0000-000000000000")
        result = default_credentials()
        assert result is not None
        assert isinstance(result.provider, CredentialsFile)
        assert result.provider().token == "from-dev-profile"

    @pytest.mark.usefixtures("clean_env")
    def test_nothing_set_returns_none(self) -> None:
        assert default_credentials() is None


# --------------------------------------------------------------------------- #
# Anthropic(credentials=...) integration
# --------------------------------------------------------------------------- #


def _mock_token_endpoint(respx_mock: MockRouter) -> None:
    respx_mock.post(TOKEN_URL).mock(
        return_value=httpx2.Response(
            200,
            json={"access_token": "sk-ant-oat01-test", "token_type": "Bearer", "expires_in": 600},
        )
    )


def _message_response() -> httpx2.Response:
    return httpx2.Response(
        200,
        json={
            "id": "msg_01",
            "type": "message",
            "role": "assistant",
            "model": "claude-opus-4-5",
            "content": [{"type": "text", "text": "hi"}],
            "stop_reason": "end_turn",
            "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1},
        },
    )


def _mock_messages_endpoint(respx_mock: MockRouter) -> None:
    respx_mock.post(f"{BASE_URL}/v1/messages").mock(return_value=_message_response())


def _mock_token_exchange(respx_mock: MockRouter, base_url: str, token: str) -> None:
    respx_mock.post(f"{base_url}{TOKEN_ENDPOINT}").mock(
        return_value=httpx2.Response(200, json={"access_token": token, "token_type": "Bearer", "expires_in": 600})
    )


def _mock_deployment(respx_mock: MockRouter, base_url: str, token: str) -> None:
    """Mock one deployment: its token endpoint mints `token` and its
    messages endpoint accepts anything. Pair with `_requests_to` to
    check that a client only ever talks to (and presents tokens from) the
    deployment it was built for."""
    _mock_token_exchange(respx_mock, base_url, token)
    respx_mock.post(f"{base_url}/v1/messages").mock(return_value=_message_response())


def _requests_to(respx_mock: MockRouter, base_url: str) -> List[httpx2.Request]:
    calls = cast("list[MockRequestCall]", respx_mock.calls)
    return [c.request for c in calls if str(c.request.url).startswith(f"{base_url}/")]


def _assert_exchanged_and_called_own_deployment(respx_mock: MockRouter, base_url: str, token: str) -> None:
    """The traffic seen by `base_url` is exactly one exchange followed by
    one request bearing the token that exchange minted."""
    requests = _requests_to(respx_mock, base_url)
    assert [str(r.url) for r in requests] == [f"{base_url}{TOKEN_ENDPOINT}", f"{base_url}/v1/messages"]
    assert json.loads(requests[0].content)["assertion"] == "ext-jwt"
    assert requests[1].headers["Authorization"] == f"Bearer {token}"


def _workload_credentials() -> WorkloadIdentityCredentials:
    return WorkloadIdentityCredentials(
        identity_token_provider=lambda: "ext-jwt",
        federation_rule_id="fdrl_01abc",
        organization_id="org-uuid",
    )


def _credentials_that_need_a_token_request(
    auth_type: str, tmp_path: pathlib.Path
) -> WorkloadIdentityCredentials | InMemoryConfig:
    if auth_type == "oidc_federation":
        return _workload_credentials()

    creds_path = tmp_path / "creds.json"
    creds_path.write_text(
        json.dumps(
            {
                "type": "oauth_token",
                "access_token": "old-tok",
                "expires_at": int(time.time()) - 1,
                "refresh_token": "refresh-old",
            }
        )
    )
    creds_path.chmod(0o600)
    return InMemoryConfig(
        {"authentication": {"type": "user_oauth", "client_id": "cid", "credentials_path": str(creds_path)}}
    )


def _send_message(client: Anthropic) -> None:
    client.messages.create(
        max_tokens=1,
        model="claude-opus-5-5",
        messages=[{"role": "user", "content": "hi"}],
    )


_URL_LEFT_OUT = "(the URL is left out because it may hold a password)"

_UNREACHABLE_BASE_URLS = [
    ("https://user:pw-dummy@gw.invalid", _URL_LEFT_OUT),
    ("https://user:a@b/dummy@gw.invalid", _URL_LEFT_OUT),
    ("https://gw.invalid", "https://gw.invalid/v1/oauth/token"),
]

_LOOPBACK_BASE_URLS = [
    ("http://localhost", "localhost"),
    ("http://localhost:8080", "localhost"),
    ("http://localhost/path", "localhost"),
    ("http://127.0.0.1:1234", "127.0.0.1"),
    ("http://[::1]:8080", "::1"),
    ("HTTP://LOCALHOST:8080", "localhost"),
    ("http://user:pw-dummy@localhost:8080", "localhost"),
]

_LOOPBACK_LOOKALIKE_BASE_URLS = [
    "http://localhost.gw.invalid",
    "http://127.0.0.1.gw.invalid",
    "http://localhost@gw.invalid",
    "http://localhost:pw-dummy@gw.invalid",
    "http://[::1]@gw.invalid",
    "http://localhost:not-a-port",
]


class _RevocableLogin:
    """A provider that serves `tok-1` until it is forced to refresh, and a server that accepts only `valid`."""

    def __init__(self) -> None:
        self.valid = "tok-1"
        self.forced: list[bool] = []

    def provider(self, *, force_refresh: bool = False) -> AccessToken:
        self.forced.append(force_refresh)
        return AccessToken(token="tok-2" if any(self.forced) else "tok-1", expires_at=None)

    def handler(self, request: httpx2.Request) -> httpx2.Response:
        authorization = request.headers.get("X-Forwarded-Authorization") or request.headers.get("Authorization")
        if authorization == f"Bearer {self.valid}":
            return _message_response()
        return httpx2.Response(401, json={"error": "revoked"}, headers={"retry-after-ms": "1"})


def _move_authorization(request: httpx2.Request) -> None:
    request.headers["X-Forwarded-Authorization"] = request.headers.pop("Authorization")


def _redact_authorization(response: httpx2.Response) -> None:
    response.request.headers["Authorization"] = "Bearer [redacted]"


class _MovingTransport(httpx2.MockTransport):
    """Moves `Authorization` on the request object it is handed, not on a copy."""

    @override
    def handle_request(self, request: httpx2.Request) -> httpx2.Response:
        _move_authorization(request)
        return super().handle_request(request)

    @override
    async def handle_async_request(self, request: httpx2.Request) -> httpx2.Response:
        _move_authorization(request)
        return await super().handle_async_request(request)


_AUTHORIZATION_CHANGED_BY = ["request-hook", "response-hook", "transport", "middleware"]


def _client_that_changes_authorization(login: _RevocableLogin, changed_by: str) -> Anthropic:
    def middleware(request: APIRequest, call_next: CallNext) -> APIResponse[Any]:
        response = call_next(request)
        _redact_authorization(response.http_response)
        return response

    transport_class = _MovingTransport if changed_by == "transport" else httpx2.MockTransport
    return Anthropic(
        credentials=login.provider,
        http_client=httpx2.Client(
            transport=transport_class(login.handler),
            event_hooks={
                "request": [_move_authorization] if changed_by == "request-hook" else [],
                "response": [_redact_authorization] if changed_by == "response-hook" else [],
            },
        ),
        middleware=[middleware] if changed_by == "middleware" else None,
    )


@pytest.mark.usefixtures("clean_env", "no_default_creds_file")
class TestAnthropicCredentials:
    @pytest.mark.respx()
    def test_failed_workload_retry_does_not_send_expired_bearer(self, respx_mock: MockRouter) -> None:
        messages = respx_mock.post(f"{BASE_URL}/v1/messages").mock(return_value=_message_response())
        exchange_calls: List[int] = []

        with time_machine.travel(1000, tick=False) as clock:

            def exchange(request: httpx2.Request) -> httpx2.Response:  # noqa: ARG001
                exchange_calls.append(1)
                if len(exchange_calls) in (2, 3):
                    clock.shift(16)
                    status = 401 if len(exchange_calls) == 2 else 503
                    return httpx2.Response(status, json={"error": "temporarily_unavailable"})
                token = "cached" if len(exchange_calls) == 1 else "fresh"
                return httpx2.Response(200, json={"access_token": token, "token_type": "Bearer", "expires_in": 600})

            respx_mock.post(TOKEN_URL).mock(side_effect=exchange)
            with _workload_credentials() as provider:
                with Anthropic(credentials=provider, max_retries=0) as client:
                    _send_message(client)
                    clock.move_to(1569)  # Model two 16s exchanges with 31s left, within the default 30s timeout.
                    with pytest.raises(WorkloadIdentityError) as exc:
                        _send_message(client)
                    assert exc.value.status_code == 503
                    assert len(exchange_calls) == 3
                    assert messages.call_count == 1

                    _send_message(client)
                    assert len(exchange_calls) == 4
                    calls = cast("list[MockRequestCall]", messages.calls)
                    assert [call.request.headers["Authorization"] for call in calls] == [
                        "Bearer cached",
                        "Bearer fresh",
                    ]

    @pytest.mark.respx()
    @pytest.mark.parametrize("refresh_delay", [59, 60, 61])
    def test_advisory_failure_checks_expiry_before_sending(self, respx_mock: MockRouter, refresh_delay: int) -> None:
        _mock_messages_endpoint(respx_mock)
        calls: List[int] = []
        failure = WorkloadIdentityError("token service unavailable")

        with time_machine.travel(1000, tick=False) as clock:

            def provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
                calls.append(1)
                if len(calls) == 1:
                    return AccessToken("cached", expires_at=1600)
                if len(calls) == 2:
                    clock.shift(refresh_delay)
                    raise failure
                return AccessToken("fresh", expires_at=2200)

            with Anthropic(credentials=provider, max_retries=0) as client:
                _send_message(client)
                clock.move_to(1540)
                if refresh_delay < 60:
                    _send_message(client)
                    assert _bearer_tokens(respx_mock) == ["cached", "cached"]
                else:
                    with pytest.raises(WorkloadIdentityError) as exc:
                        _send_message(client)
                    assert exc.value is failure
                    assert _bearer_tokens(respx_mock) == ["cached"]

                _send_message(client)
                assert _bearer_tokens(respx_mock)[-1] == "fresh"
                assert len(calls) == 3

    @pytest.mark.respx()
    def test_messages_request_has_bearer_and_beta(self, respx_mock: MockRouter) -> None:
        _mock_token_endpoint(respx_mock)
        _mock_messages_endpoint(respx_mock)

        client = Anthropic(
            credentials=WorkloadIdentityCredentials(
                identity_token_provider=lambda: "ext-jwt",
                federation_rule_id="fdrl_01abc",
                organization_id="org-uuid",
            ),
        )
        _send_message(client)

        calls = cast("list[MockRequestCall]", respx_mock.calls)
        msg_calls = [c for c in calls if str(c.request.url).endswith("/v1/messages")]
        assert len(msg_calls) == 1
        req = msg_calls[0].request
        assert req.headers["Authorization"] == "Bearer sk-ant-oat01-test"
        # Authenticated API requests carry oauth-2025-04-20 (API beta) —
        # NOT the federation beta, which is only for jwt-bearer
        # exchanges at /v1/oauth/token.
        msg_flags = {f.strip() for f in req.headers["anthropic-beta"].split(",")}
        assert OAUTH_API_BETA_HEADER in msg_flags
        assert FEDERATION_BETA_HEADER not in msg_flags
        assert "X-Api-Key" not in req.headers

    @pytest.mark.respx()
    def test_workload_identity_inherits_client_base_url(self, respx_mock: MockRouter) -> None:
        """An explicitly-passed WorkloadIdentityCredentials with no `base_url`
        adopts the client's `base_url` for the token exchange, so the user
        doesn't have to pass the same URL twice."""
        custom_base = "https://api-staging.example"
        respx_mock.post(f"{custom_base}{TOKEN_ENDPOINT}").mock(
            return_value=httpx2.Response(200, json={"access_token": "tok-staging", "expires_in": 600})
        )
        respx_mock.post(f"{custom_base}/v1/messages").mock(
            return_value=httpx2.Response(
                200,
                json={
                    "id": "msg_01",
                    "type": "message",
                    "role": "assistant",
                    "model": "claude-opus-4-5",
                    "content": [{"type": "text", "text": "hi"}],
                    "stop_reason": "end_turn",
                    "stop_sequence": None,
                    "usage": {"input_tokens": 1, "output_tokens": 1},
                },
            )
        )

        client = Anthropic(
            credentials=WorkloadIdentityCredentials(
                identity_token_provider=lambda: "ext-jwt",
                federation_rule_id="fdrl_01abc",
                organization_id="org-uuid",
            ),
            base_url=custom_base,
        )
        _send_message(client)

        calls = cast("list[MockRequestCall]", respx_mock.calls)
        token_calls = [c for c in calls if TOKEN_ENDPOINT in str(c.request.url)]
        assert len(token_calls) == 1
        assert str(token_calls[0].request.url) == f"{custom_base}{TOKEN_ENDPOINT}"
        msg_calls = [c for c in calls if str(c.request.url).endswith("/v1/messages")]
        assert msg_calls[0].request.headers["Authorization"] == "Bearer tok-staging"

    @pytest.mark.respx()
    def test_token_endpoint_called_once_across_requests(self, respx_mock: MockRouter) -> None:
        _mock_token_endpoint(respx_mock)
        _mock_messages_endpoint(respx_mock)

        client = Anthropic(
            credentials=WorkloadIdentityCredentials(
                identity_token_provider=lambda: "ext-jwt",
                federation_rule_id="fdrl_01abc",
                organization_id="org-uuid",
            ),
        )

        _send_message(client)
        _send_message(client)

        calls = cast("list[MockRequestCall]", respx_mock.calls)
        token_calls = [c for c in calls if TOKEN_ENDPOINT in str(c.request.url)]
        msg_calls = [c for c in calls if str(c.request.url).endswith("/v1/messages")]
        assert len(token_calls) == 1
        assert len(msg_calls) == 2

    @pytest.mark.respx()
    def test_static_token_credentials(self, respx_mock: MockRouter) -> None:
        _mock_messages_endpoint(respx_mock)
        client = Anthropic(credentials=StaticToken("static-bearer"))
        _send_message(client)

        req = cast("list[MockRequestCall]", respx_mock.calls)[0].request
        assert req.headers["Authorization"] == "Bearer static-bearer"
        assert OAUTH_API_BETA_HEADER in req.headers["anthropic-beta"]

    @pytest.mark.respx()
    def test_beta_header_not_duplicated(self, respx_mock: MockRouter) -> None:
        _mock_messages_endpoint(respx_mock)
        client = Anthropic(credentials=StaticToken("static-bearer"))
        client.messages.create(
            max_tokens=1,
            model="claude-opus-5-5",
            messages=[{"role": "user", "content": "hi"}],
            extra_headers={"anthropic-beta": OAUTH_API_BETA_HEADER},
        )
        req = cast("list[MockRequestCall]", respx_mock.calls)[0].request
        assert req.headers["anthropic-beta"] == OAUTH_API_BETA_HEADER

    @pytest.mark.respx()
    def test_beta_header_dedupe_is_token_based(self, respx_mock: MockRouter) -> None:
        """The dedupe check matches whole comma-separated flags, not substrings.
        A pre-existing flag containing the OAuth beta as a prefix (e.g. a future
        suffixed variant) must NOT prevent the SDK from adding its own flag."""
        _mock_token_endpoint(respx_mock)
        _mock_messages_endpoint(respx_mock)
        client = Anthropic(
            credentials=WorkloadIdentityCredentials(
                identity_token_provider=lambda: "ext-jwt",
                federation_rule_id="fdrl_x",
                organization_id="org-uuid",
            ),
        )
        client.messages.create(
            max_tokens=1,
            model="claude-opus-5-5",
            messages=[{"role": "user", "content": "hi"}],
            extra_headers={"anthropic-beta": f"{OAUTH_API_BETA_HEADER}-future-variant"},
        )
        msg_calls = [
            c for c in cast("list[MockRequestCall]", respx_mock.calls) if str(c.request.url).endswith("/v1/messages")
        ]
        flags = [f.strip() for f in msg_calls[0].request.headers["anthropic-beta"].split(",")]
        assert OAUTH_API_BETA_HEADER in flags
        assert f"{OAUTH_API_BETA_HEADER}-future-variant" in flags
        assert (
            msg_calls[0].request.headers["anthropic-beta"]
            == f"{OAUTH_API_BETA_HEADER}-future-variant,{OAUTH_API_BETA_HEADER}"
        )

    @pytest.mark.respx()
    def test_zero_config_workload_identity_from_env(
        self, respx_mock: MockRouter, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        f = tmp_path / "jwt"
        f.write_text("env-jwt")
        clean_env.setenv("ANTHROPIC_IDENTITY_TOKEN_FILE", str(f))
        clean_env.setenv("ANTHROPIC_FEDERATION_RULE_ID", "fdrl_01abc")
        clean_env.setenv("ANTHROPIC_ORGANIZATION_ID", "org-uuid")

        _mock_token_endpoint(respx_mock)
        _mock_messages_endpoint(respx_mock)

        client = Anthropic()
        assert isinstance(client.credentials, WorkloadIdentityCredentials)
        _send_message(client)

        calls = cast("list[MockRequestCall]", respx_mock.calls)
        token_calls = [c for c in calls if TOKEN_ENDPOINT in str(c.request.url)]
        msg_calls = [c for c in calls if str(c.request.url).endswith("/v1/messages")]
        assert len(token_calls) == 1
        assert json.loads(token_calls[0].request.content)["assertion"] == "env-jwt"
        assert msg_calls[0].request.headers["Authorization"] == "Bearer sk-ant-oat01-test"

    @pytest.mark.respx()
    def test_zero_config_workload_identity_beats_active_profile(
        self, respx_mock: MockRouter, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        clean_env.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path))
        (tmp_path / "active_config").write_text("prod")
        _write_profile(tmp_path, "prod", {"type": "external"}, {"access_token": "sk-ant-oat01-file"})
        clean_env.setenv("ANTHROPIC_IDENTITY_TOKEN", "env-jwt")
        clean_env.setenv("ANTHROPIC_FEDERATION_RULE_ID", "fdrl_01abc")
        clean_env.setenv("ANTHROPIC_ORGANIZATION_ID", "org-uuid")

        _mock_token_endpoint(respx_mock)
        _mock_messages_endpoint(respx_mock)

        assert isinstance(AsyncAnthropic().credentials, WorkloadIdentityCredentials)
        _send_message(Anthropic())

        requests = [c.request for c in cast("list[MockRequestCall]", respx_mock.calls)]
        assert [str(r.url) for r in requests] == [TOKEN_URL, f"{BASE_URL}/v1/messages"]
        assert json.loads(requests[0].content)["assertion"] == "env-jwt"
        assert requests[1].headers["Authorization"] == "Bearer sk-ant-oat01-test"

    @pytest.mark.respx()
    def test_zero_config_credentials_file_from_env(
        self, respx_mock: MockRouter, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        # no_default_creds_file patched _config_dir → empty dir; re-point at tmp_path
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        clean_env.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path))
        _write_profile(tmp_path, "default", {"type": "external"}, {"access_token": "sk-ant-oat01-file"})

        _mock_messages_endpoint(respx_mock)

        client = Anthropic()
        assert isinstance(client.credentials, CredentialsFile)
        _send_message(client)

        req = cast("list[MockRequestCall]", respx_mock.calls)[0].request
        assert req.headers["Authorization"] == "Bearer sk-ant-oat01-file"

    def test_profile_base_url_adopted_by_client(self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path) -> None:
        """Outbound: a zero-arg `Anthropic()` adopts the active profile's
        `base_url` when the user supplied neither `base_url=` nor
        `ANTHROPIC_BASE_URL`. Precedence: kwarg > env > profile > default."""
        clean_env.delenv("ANTHROPIC_BASE_URL", raising=False)
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        clean_env.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path))
        _write_profile(
            tmp_path,
            "default",
            {"type": "external", "base_url": "https://staging.example"},
            {"access_token": "sk-ant-oat01-x"},
        )

        # profile base_url → client.base_url
        assert str(Anthropic().base_url).rstrip("/") == "https://staging.example"
        assert str(AsyncAnthropic().base_url).rstrip("/") == "https://staging.example"

        # ANTHROPIC_BASE_URL beats profile
        clean_env.setenv("ANTHROPIC_BASE_URL", "https://env.example")
        assert str(Anthropic().base_url).rstrip("/") == "https://env.example"
        clean_env.delenv("ANTHROPIC_BASE_URL", raising=False)

        # base_url= kwarg beats profile
        assert str(Anthropic(base_url="https://kwarg.example").base_url).rstrip("/") == "https://kwarg.example"

        # profile without base_url → hardcoded default
        _write_profile(
            tmp_path,
            "default",
            {"type": "external"},
            {"access_token": "sk-ant-oat01-x"},
        )
        assert str(Anthropic().base_url).rstrip("/") == "https://api.anthropic.com"

    def test_config_dict_base_url_adopted_by_client(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        """Outbound, `config=` path: `Anthropic(config={"base_url": ...})`
        adopts the dict's `base_url` for API requests when no kwarg/env is
        set, mirroring the disk-profile behaviour."""
        clean_env.delenv("ANTHROPIC_BASE_URL", raising=False)
        creds_path = tmp_path / "creds.json"
        creds_path.write_text(json.dumps({"type": "oauth_token", "access_token": "sk-ant-oat01-x"}))
        creds_path.chmod(0o600)
        cfg = {
            "base_url": "https://staging.example",
            "authentication": {"type": "user_oauth", "credentials_path": str(creds_path)},
        }

        assert str(Anthropic(config=cfg).base_url).rstrip("/") == "https://staging.example"
        assert str(AsyncAnthropic(config=cfg).base_url).rstrip("/") == "https://staging.example"

        # explicit base_url= still wins over config dict
        assert (
            str(Anthropic(config=cfg, base_url="https://kwarg.example").base_url).rstrip("/") == "https://kwarg.example"
        )

    @pytest.mark.parametrize("client_cls", [Anthropic, AsyncAnthropic])
    @pytest.mark.parametrize("auth_type", ["oidc_federation", "user_oauth"])
    @pytest.mark.parametrize(
        ("base_url", "shown"),
        [
            ("http://user:pw-dummy@gw.invalid", _URL_LEFT_OUT),
            ("http://user:a@b/dummy@gw.invalid", _URL_LEFT_OUT),
            ("http://user:pw?dummy@gw.invalid", _URL_LEFT_OUT),
            ("http://user:pw#dummy@gw.invalid", _URL_LEFT_OUT),
            ("http://gw.invalid", "(got 'http://gw.invalid')"),
            ("http://gw.invalid:8080/v1", "(got 'http://gw.invalid:8080/v1')"),
            # `httpx2.URL.host` raises `idna.IDNAError` for this host.
            ("http://gw-xn--.invalid", "(got 'http://gw-xn--.invalid')"),
        ],
    )
    def test_http_base_url_error_leaves_out_url_with_password(
        self, base_url: str, shown: str, auth_type: str, client_cls: type[Anthropic] | type[AsyncAnthropic]
    ) -> None:
        with pytest.raises(CredentialsError) as exc_info:
            client_cls(
                config={"base_url": base_url, "authentication": {"type": auth_type, "credentials_path": "creds.json"}}
            )
        assert str(exc_info.value) == (
            f"config: base_url must use https {shown}; the token-exchange endpoint "
            "carries secret material and cannot be used over cleartext HTTP."
        )

    @pytest.mark.parametrize("client_cls", [Anthropic, AsyncAnthropic])
    @pytest.mark.parametrize("source", ["argument", "environment", "profile"])
    def test_http_base_url_error_leaves_out_password_from_any_source(
        self,
        source: str,
        client_cls: type[Anthropic] | type[AsyncAnthropic],
        clean_env: pytest.MonkeyPatch,
        tmp_path: pathlib.Path,
    ) -> None:
        base_url = "http://user:pw-dummy@gw.invalid"
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        clean_env.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path))
        _write_profile(
            tmp_path,
            "default",
            {"type": "external", **({"base_url": base_url} if source == "profile" else {})},
            {"access_token": "sk-ant-oat01-file"},
        )
        if source == "environment":
            clean_env.setenv("ANTHROPIC_BASE_URL", base_url)

        with pytest.raises(CredentialsError) as exc_info:
            client_cls(base_url=base_url if source == "argument" else None)
        assert str(exc_info.value) == (
            f"{tmp_path / 'configs' / 'default.json'}: base_url must use https {_URL_LEFT_OUT}; the token-exchange "
            "endpoint carries secret material and cannot be used over cleartext HTTP."
        )

    @pytest.mark.respx()
    @pytest.mark.parametrize(("base_url", "shown"), _UNREACHABLE_BASE_URLS)
    def test_unreachable_token_endpoint_error_leaves_out_url_with_password(
        self, respx_mock: MockRouter, base_url: str, shown: str
    ) -> None:
        respx_mock.route().mock(side_effect=httpx2.ConnectError("network down"))
        client = Anthropic(credentials=_workload_credentials(), base_url=base_url, max_retries=0)
        with pytest.raises(WorkloadIdentityError) as exc_info:
            _send_message(client)
        assert str(exc_info.value) == f"Failed to reach token endpoint {shown}: network down"
        assert isinstance(exc_info.value, APIConnectionError)
        assert not exc_info.value.request.url.userinfo

    @pytest.mark.respx()
    @pytest.mark.parametrize("auth_type", ["oidc_federation", "user_oauth"])
    def test_token_request_that_loses_its_connection_raises_connection_error(
        self, respx_mock: MockRouter, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path, auth_type: str
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", low_retry_timeout)
        error = httpx2.RemoteProtocolError("Server disconnected without sending a response.")
        token_route = respx_mock.post(TOKEN_URL).mock(side_effect=error)
        client = Anthropic(credentials=_credentials_that_need_a_token_request(auth_type, tmp_path), max_retries=1)

        with pytest.raises(APIConnectionError) as exc_info:
            _send_message(client)

        assert exc_info.value.__cause__ is error
        assert isinstance(exc_info.value, WorkloadIdentityError)
        assert exc_info.value.request.url == TOKEN_URL
        assert token_route.call_count == 2

    @pytest.mark.respx()
    @pytest.mark.parametrize("auth_type", ["oidc_federation", "user_oauth"])
    def test_refused_token_request_is_not_a_connection_error(
        self, respx_mock: MockRouter, tmp_path: pathlib.Path, auth_type: str
    ) -> None:
        token_route = respx_mock.post(TOKEN_URL).mock(
            return_value=httpx2.Response(400, json={"error": "invalid_grant"})
        )
        client = Anthropic(credentials=_credentials_that_need_a_token_request(auth_type, tmp_path))

        with pytest.raises(WorkloadIdentityError) as exc_info:
            _send_message(client)

        assert not isinstance(exc_info.value, APIConnectionError)
        assert token_route.call_count == 1

    @pytest.mark.parametrize("client_cls", [Anthropic, AsyncAnthropic])
    @pytest.mark.parametrize("auth_type", ["oidc_federation", "user_oauth"])
    @pytest.mark.parametrize("base_url", _LOOPBACK_LOOKALIKE_BASE_URLS)
    def test_http_base_url_that_only_starts_like_loopback_rejected(
        self, base_url: str, auth_type: str, client_cls: type[Anthropic] | type[AsyncAnthropic]
    ) -> None:
        with pytest.raises(CredentialsError, match="config: base_url must use https"):
            client_cls(
                config={"base_url": base_url, "authentication": {"type": auth_type, "credentials_path": "creds.json"}}
            )

    @pytest.mark.respx(assert_all_called=False)
    @pytest.mark.parametrize("base_url", _LOOPBACK_LOOKALIKE_BASE_URLS)
    def test_http_base_url_that_only_starts_like_loopback_gets_no_request(
        self, respx_mock: MockRouter, base_url: str
    ) -> None:
        route = respx_mock.route().mock(side_effect=httpx2.ConnectError("network down"))
        with pytest.raises(CredentialsError, match="base_url must use https"):
            _send_message(Anthropic(credentials=_workload_credentials(), base_url=base_url))
        assert not route.called

    @pytest.mark.respx()
    @pytest.mark.parametrize(("base_url", "host"), _LOOPBACK_BASE_URLS)
    def test_http_loopback_base_url_gets_the_exchange(self, respx_mock: MockRouter, base_url: str, host: str) -> None:
        _mock_deployment(respx_mock, base_url, "tok")
        _send_message(Anthropic(credentials=_workload_credentials(), base_url=base_url))
        exchange = cast("list[MockRequestCall]", respx_mock.calls)[0].request
        assert (exchange.url.scheme, exchange.url.host) == ("http", host)
        assert json.loads(exchange.content)["assertion"] == "ext-jwt"

    @pytest.mark.respx()
    def test_workspace_id_header_from_config(
        self, respx_mock: MockRouter, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        """workspace_id in the config file → anthropic-workspace-id header on API requests."""
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        clean_env.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path))
        _write_profile(
            tmp_path,
            "default",
            {"type": "external", "workspace_id": "wrkspc_01abc"},
            {"access_token": "sk-ant-oat01-file"},
        )

        _mock_messages_endpoint(respx_mock)

        client = Anthropic()
        _send_message(client)
        client.messages.create(
            max_tokens=1,
            model="claude-opus-5-5",
            messages=[{"role": "user", "content": "hi"}],
            workspace_id="wrkspc_req",
        )

        calls = cast("list[MockRequestCall]", respx_mock.calls)
        assert calls[0].request.headers["anthropic-workspace-id"] == "wrkspc_01abc"
        assert calls[1].request.headers["anthropic-workspace-id"] == "wrkspc_req"

    @pytest.mark.respx()
    def test_401_invalidates_cache_and_retries_once(self, respx_mock: MockRouter) -> None:
        """On 401 we invalidate the cache and retry the current request once
        with a freshly minted token. A second 401 is not retried (single-shot
        guard via x-stainless-retry-count)."""
        provider_calls: List[str] = []

        def provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            provider_calls.append("called")
            return AccessToken(token=f"tok-{len(provider_calls)}", expires_at=None)

        # 401 then 200 — the retry should succeed transparently.
        respx_mock.post(f"{BASE_URL}/v1/messages").mock(
            side_effect=[
                httpx2.Response(401, json={"error": "unauthorized"}),
                httpx2.Response(
                    200,
                    json={
                        "id": "msg_01",
                        "type": "message",
                        "role": "assistant",
                        "model": "claude-opus-4-5",
                        "content": [{"type": "text", "text": "hi"}],
                        "stop_reason": "end_turn",
                        "stop_sequence": None,
                        "usage": {"input_tokens": 1, "output_tokens": 1},
                    },
                ),
            ],
        )
        client = Anthropic(credentials=provider, max_retries=2)
        _send_message(client)
        assert len(provider_calls) == 2
        calls = cast("list[MockRequestCall]", respx_mock.calls)
        assert calls[0].request.headers["Authorization"] == "Bearer tok-1"
        assert calls[1].request.headers["Authorization"] == "Bearer tok-2"

    @pytest.mark.respx()
    def test_401_retry_is_single_shot(self, respx_mock: MockRouter) -> None:
        """Two consecutive 401s → exactly one retry, then the error surfaces
        even with max_retries > 1 remaining."""
        respx_mock.post(f"{BASE_URL}/v1/messages").mock(
            return_value=httpx2.Response(401, json={"error": "unauthorized"}),
        )
        provider_calls: List[str] = []

        def provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            provider_calls.append("called")
            return AccessToken(token=f"tok-{len(provider_calls)}", expires_at=None)

        client = Anthropic(credentials=provider, max_retries=3)
        with pytest.raises(anthropic.AuthenticationError):
            _send_message(client)
        assert len(provider_calls) == 2  # initial + one retry
        assert len(cast("list[MockRequestCall]", respx_mock.calls)) == 2

    def test_late_401_for_replaced_token_does_not_refresh_again(self) -> None:
        """A 401 for a token the cache already replaced is retried with the newer token."""
        provider_calls: list[bool] = []
        bearers: list[str] = []

        def provider(*, force_refresh: bool = False) -> AccessToken:
            provider_calls.append(force_refresh)
            return AccessToken(token=f"tok-{len(provider_calls)}", expires_at=None)

        def handler(request: httpx2.Request) -> httpx2.Response:
            bearers.append(request.headers["Authorization"])
            if request.headers["Authorization"] != "Bearer tok-1":
                return _message_response()
            if len(bearers) == 1:
                # A second request refreshes before the first one's 401 arrives.
                _send_message(client)
            return httpx2.Response(401, json={"error": "revoked"}, headers={"retry-after-ms": "1"})

        client = Anthropic(credentials=provider, http_client=httpx2.Client(transport=httpx2.MockTransport(handler)))

        _send_message(client)

        assert provider_calls == [False, True]
        assert bearers == ["Bearer tok-1", "Bearer tok-1", "Bearer tok-2", "Bearer tok-2"]

    def test_late_401_forces_refresh_for_per_request_tokens(self) -> None:
        """A per-request token (`expires_at=0`) differs on every call, so a late 401 still forces a refresh."""
        forced: list[bool] = []
        bearers: list[str] = []

        def provider(*, force_refresh: bool = False) -> AccessToken:
            forced.append(force_refresh)
            prefix = "good" if any(forced) else "bad"
            return AccessToken(token=f"{prefix}-{len(forced)}", expires_at=0)

        def handler(request: httpx2.Request) -> httpx2.Response:
            bearers.append(request.headers["Authorization"])
            if len(bearers) == 1:
                _send_message(client)
                return httpx2.Response(401, json={"error": "revoked"}, headers={"retry-after-ms": "1"})
            return _message_response()

        client = Anthropic(credentials=provider, http_client=httpx2.Client(transport=httpx2.MockTransport(handler)))

        _send_message(client)

        assert forced == [False, False, True]

    @pytest.mark.parametrize("changed_by", _AUTHORIZATION_CHANGED_BY)
    def test_401_refreshes_when_authorization_was_changed_on_the_request(self, changed_by: str) -> None:
        """A revoked token is dropped even if the request no longer shows it by the time the 401 is handled."""
        login = _RevocableLogin()
        client = _client_that_changes_authorization(login, changed_by)
        _send_message(client)
        login.valid = "tok-2"

        _send_message(client)
        _send_message(client)

        assert login.forced == [False, True]

    def test_401_refreshes_on_the_next_call_when_max_retries_is_zero(self) -> None:
        login = _RevocableLogin()
        transport = httpx2.MockTransport(login.handler)
        client = Anthropic(credentials=login.provider, http_client=httpx2.Client(transport=transport), max_retries=0)
        _send_message(client)
        login.valid = "tok-2"

        with pytest.raises(anthropic.AuthenticationError):
            _send_message(client)
        assert login.forced == [False]

        _send_message(client)
        assert login.forced == [False, True]

    @pytest.mark.parametrize("header", ["Authorization", "X-Api-Key"])
    def test_401_for_a_request_with_its_own_credential_keeps_the_cached_token(self, header: str) -> None:
        login = _RevocableLogin()
        client = Anthropic(
            credentials=login.provider, http_client=httpx2.Client(transport=httpx2.MockTransport(login.handler))
        )
        _send_message(client)

        with pytest.raises(anthropic.AuthenticationError):
            _send_message(client.with_options(default_headers={header: "Bearer other"}))
        _send_message(client)

        assert login.forced == [False]

    def test_401_retry_forces_refresh_while_another_request_is_fetching(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A 401 retry gets a new token even when another request's non-forced provider call returns first."""
        import threading as _threading

        revoked: List[str] = []
        force_seen: List[bool] = []
        bearers: List[str] = []
        s_in_provider, release_s, s_fetched, r_done = (_threading.Event() for _ in range(4))

        def provider(*, force_refresh: bool = False) -> AccessToken:
            force_seen.append(force_refresh)
            if _threading.current_thread().name == "S" and not s_in_provider.is_set():
                s_in_provider.set()
                assert release_s.wait(5)
            return AccessToken("tok-2" if True in force_seen else "tok-1", expires_at=0)

        def handler(request: httpx2.Request) -> httpx2.Response:
            if _threading.current_thread().name == "S":
                s_fetched.set()
                assert r_done.wait(5)
            else:
                bearers.append(request.headers["Authorization"])
            if request.headers["Authorization"] in revoked:
                return httpx2.Response(401, json={"error": "revoked"}, headers={"retry-after-ms": "1"})
            return _message_response()

        def invalidate_then_let_s_finish(cache: TokenCache, token: str) -> None:
            invalidate(cache, token)
            release_s.set()
            assert s_fetched.wait(5)

        invalidate = TokenCache._invalidate_rejected
        monkeypatch.setattr(TokenCache, "_invalidate_rejected", invalidate_then_let_s_finish)
        transport = httpx2.MockTransport(handler)
        client = Anthropic(credentials=provider, http_client=httpx2.Client(transport=transport), max_retries=2)
        _send_message(client)
        revoked.append("Bearer tok-1")
        s = _threading.Thread(target=_send_message, args=(client,), name="S", daemon=True)
        s.start()
        assert s_in_provider.wait(5)
        try:
            _send_message(client)
        finally:
            r_done.set()
            release_s.set()
            s.join(timeout=5)
        assert not s.is_alive(), "the concurrent request deadlocked"
        assert bearers == ["Bearer tok-1", "Bearer tok-1", "Bearer tok-2"]
        # Sliced because S's own 401 retry may or may not have made a fifth call by now.
        assert force_seen[:4] == [False, False, False, True]

    @pytest.mark.respx()
    def test_api_key_precedence_preserved(
        self, respx_mock: MockRouter, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        # ANTHROPIC_API_KEY takes precedence over the credential chain — credentials
        # stays None and the key is sent (existing behavior preserved).
        clean_env.setenv("ANTHROPIC_API_KEY", "sk-ant-api-key")
        # also set chain env vars; they should be ignored
        clean_env.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path))
        _write_profile(tmp_path, "default", {"type": "external"}, {"access_token": "should-not-be-used"})

        _mock_messages_endpoint(respx_mock)

        client = Anthropic()
        assert client.credentials is None
        assert client._token_cache is None
        _send_message(client)

        req = cast("list[MockRequestCall]", respx_mock.calls)[0].request
        assert req.headers["Authorization"] == "Bearer sk-ant-api-key"
        assert "X-Api-Key" not in req.headers

    def test_copy_propagates_credentials(self) -> None:
        creds = StaticToken("a")
        client = Anthropic(credentials=creds)
        copied = client.copy()
        assert copied.credentials is creds
        # The TokenCache instance is shared so a with_options() copy doesn't
        # trigger an independent token exchange.
        assert copied._token_cache is client._token_cache

        other = StaticToken("b")
        copied2 = client.copy(credentials=other)
        assert copied2.credentials is other
        assert copied2._token_cache is not client._token_cache

        cleared = client.copy(credentials=None, api_key="x")
        assert cleared.credentials is None
        assert cleared._token_cache is None

    def test_with_options_alias(self) -> None:
        client = Anthropic(credentials=StaticToken("a"))
        copied = client.with_options(max_retries=7)
        assert copied.max_retries == 7
        assert copied.credentials is client.credentials

    @pytest.mark.respx()
    def test_copy_with_different_base_url_exchanges_per_client(self, respx_mock: MockRouter) -> None:
        """`copy(base_url=...)` must not move the parent's token exchange:
        each client exchanges its assertion at its own host and only ever
        presents the token that host minted."""
        _mock_deployment(respx_mock, BASE_URL, "tok-primary")
        _mock_deployment(respx_mock, OTHER_BASE_URL, "tok-other")
        parent = Anthropic(credentials=_workload_credentials())
        child = parent.copy(base_url=OTHER_BASE_URL)

        # Child first: a parent whose provider had been rebound by the copy
        # would now exchange at (and send the other host's token to) the
        # wrong deployment.
        _send_message(child)
        _send_message(parent)

        _assert_exchanged_and_called_own_deployment(respx_mock, OTHER_BASE_URL, "tok-other")
        _assert_exchanged_and_called_own_deployment(respx_mock, BASE_URL, "tok-primary")

    @pytest.mark.respx()
    def test_shared_provider_binds_per_client(self, respx_mock: MockRouter) -> None:
        """The same isolation holds when one provider instance is passed to
        two clients directly: the first client keeps its binding."""
        _mock_deployment(respx_mock, BASE_URL, "tok-primary")
        _mock_deployment(respx_mock, OTHER_BASE_URL, "tok-other")
        creds = _workload_credentials()
        primary = Anthropic(credentials=creds)
        other = Anthropic(credentials=creds, base_url=OTHER_BASE_URL)
        assert primary.credentials is creds

        _send_message(other)
        _send_message(primary)

        _assert_exchanged_and_called_own_deployment(respx_mock, OTHER_BASE_URL, "tok-other")
        _assert_exchanged_and_called_own_deployment(respx_mock, BASE_URL, "tok-primary")

    @pytest.mark.respx()
    def test_copy_with_same_base_url_shares_token_exchange(self, respx_mock: MockRouter) -> None:
        """A copy targeting the same deployment (here spelled without the
        trailing slash the client normalises to) keeps sharing the parent's
        provider and cache: one exchange serves both."""
        _mock_deployment(respx_mock, BASE_URL, "tok-primary")
        parent = Anthropic(credentials=_workload_credentials())
        child = parent.copy(base_url=BASE_URL)
        assert child.credentials is parent.credentials

        _send_message(child)
        _send_message(parent)

        requests = _requests_to(respx_mock, BASE_URL)
        assert [str(r.url) for r in requests] == [TOKEN_URL, f"{BASE_URL}/v1/messages", f"{BASE_URL}/v1/messages"]
        assert all(r.headers["Authorization"] == "Bearer tok-primary" for r in requests[1:])

    @pytest.mark.respx()
    def test_copy_of_federation_profile_client_exchanges_per_client(
        self, respx_mock: MockRouter, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Profile-backed federation: the copy exchanges at its own host and
        stays out of the profile's on-disk token cache, which belongs to the
        parent's deployment."""
        monkeypatch.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        jwt_path = tmp_path / "jwt"
        jwt_path.write_text("ext-jwt")
        _write_profile(
            tmp_path,
            "fed",
            {
                "type": "workload_identity",
                "identity_token": {"source": "file", "path": str(jwt_path)},
                "federation_rule_id": "fdrl_01abc",
                "organization_id": "org-uuid",
            },
        )
        _mock_deployment(respx_mock, BASE_URL, "tok-primary")
        _mock_deployment(respx_mock, OTHER_BASE_URL, "tok-other")
        parent = Anthropic(profile="fed")
        child = parent.copy(base_url=OTHER_BASE_URL)

        _send_message(child)
        _send_message(parent)

        _assert_exchanged_and_called_own_deployment(respx_mock, OTHER_BASE_URL, "tok-other")
        _assert_exchanged_and_called_own_deployment(respx_mock, BASE_URL, "tok-primary")
        on_disk = json.loads((tmp_path / "credentials" / "fed.json").read_text())
        assert on_disk["access_token"] == "tok-primary"

    @pytest.mark.respx()
    def test_copy_of_user_oauth_profile_client_keeps_refresh_endpoint(
        self, respx_mock: MockRouter, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A user_oauth profile's refresh token belongs to the deployment that
        issued it: a copy pointed at another host still refreshes at the
        parent's host rather than posting the refresh token elsewhere."""
        monkeypatch.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        _write_profile(
            tmp_path,
            "oauth",
            {"type": "authorized_user", "client_id": "cid"},
            {"access_token": "stale", "expires_at": int(time.time()) - 1, "refresh_token": "rt"},
        )
        _mock_token_exchange(respx_mock, BASE_URL, "tok-refreshed")
        respx_mock.post(f"{OTHER_BASE_URL}/v1/messages").mock(return_value=_message_response())
        parent = Anthropic(profile="oauth")
        child = parent.copy(base_url=OTHER_BASE_URL)
        assert child.credentials is parent.credentials

        _send_message(child)

        assert [str(r.url) for r in _requests_to(respx_mock, BASE_URL)] == [TOKEN_URL]
        other_requests = _requests_to(respx_mock, OTHER_BASE_URL)
        assert [str(r.url) for r in other_requests] == [f"{OTHER_BASE_URL}/v1/messages"]
        assert other_requests[0].headers["Authorization"] == "Bearer tok-refreshed"

    @pytest.mark.respx()
    def test_config_param_builds_in_memory_federation(self, respx_mock: MockRouter, tmp_path: pathlib.Path) -> None:
        """`Anthropic(config={...})` accepts a config-file-shaped dict and
        wires it through to a federation provider, including `workspace_id`
        as a default header."""
        jwt_path = tmp_path / "jwt"
        jwt_path.write_text("ext-jwt-value")
        _mock_token_endpoint(respx_mock)
        _mock_messages_endpoint(respx_mock)

        client = Anthropic(
            config={
                "organization_id": "org_x",
                "workspace_id": "wrkspc_x",
                "authentication": {
                    "type": "oidc_federation",
                    "federation_rule_id": "fdrl_x",
                    "identity_token": {"source": "file", "path": str(jwt_path)},
                },
            }
        )
        assert isinstance(client.credentials, InMemoryConfig)
        _send_message(client)
        msg_req = cast("list[MockRequestCall]", respx_mock.calls)[-1].request
        assert msg_req.headers["Authorization"] == "Bearer sk-ant-oat01-test"
        # Federation profiles send workspace_id in the exchange body, not as a header.
        assert "anthropic-workspace-id" not in msg_req.headers
        token_req = cast("list[MockRequestCall]", respx_mock.calls)[0].request
        assert json.loads(token_req.content)["workspace_id"] == "wrkspc_x"

    def test_explicit_config_beats_env_api_key(self, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Explicit `config=` is step 1 and beats env `ANTHROPIC_API_KEY`
        (step 2). The env api_key is ignored entirely and the config-derived
        credentials provider wins.
        """
        monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-from-env")
        jwt_path = tmp_path / "jwt"
        jwt_path.write_text("ext-jwt.ext-jwt.ext-jwt")
        client = Anthropic(
            config={
                "organization_id": "org_x",
                "authentication": {
                    "type": "oidc_federation",
                    "federation_rule_id": "fdrl_x",
                    "identity_token": {"source": "file", "path": str(jwt_path)},
                },
            }
        )
        assert client.api_key is None
        assert isinstance(client.credentials, InMemoryConfig)

    def test_profile_param_loads_named_profile(self, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """`Anthropic(profile="staging")` loads `configs/staging.json` from
        the config directory, equivalent to setting `ANTHROPIC_PROFILE`."""
        monkeypatch.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        _write_profile(
            tmp_path,
            "staging",
            config={"type": "external", "base_url": "https://staging.example"},
            credentials={"access_token": "sk-ant-oat01-staging"},
        )
        client = Anthropic(profile="staging")
        assert isinstance(client.credentials, CredentialsFile)
        assert client.credentials.profile == "staging"
        assert str(client.base_url).rstrip("/") == "https://staging.example"

    def test_explicit_profile_beats_env_api_key(self, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Explicit `profile=` is a constructor argument and beats env
        `ANTHROPIC_API_KEY` — the env var is not consulted."""
        monkeypatch.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-from-env")
        _write_profile(tmp_path, "dev", config={"type": "external"}, credentials={"access_token": "sk-ant-oat01-dev"})
        client = Anthropic(profile="dev")
        assert client.api_key is None
        assert isinstance(client.credentials, CredentialsFile)
        assert client.credentials.profile == "dev"

    def test_workload_identity_error_propagates_through_request_flow(self) -> None:
        """A WorkloadIdentityError raised from the credential provider must
        bubble out of messages.create() as-is, not wrapped in
        APIConnectionError, and must not trigger retries."""
        provider_calls: List[str] = []

        def failing_provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            provider_calls.append("called")
            raise WorkloadIdentityError(
                "simulated 403",
                status_code=403,
                body={"error": {"type": "permission_error", "message": "Permission denied"}},
            )

        client = Anthropic(credentials=failing_provider, max_retries=3)
        with pytest.raises(WorkloadIdentityError) as exc_info:
            _send_message(client)
        assert exc_info.value.status_code == 403
        body = cast("Dict[str, Any]", exc_info.value.body)
        assert body["error"]["type"] == "permission_error"
        assert len(provider_calls) == 1

    def test_duck_typed_token_is_rejected(self) -> None:
        class TokenTuple(NamedTuple):
            token: str
            expires_at: Optional[int] = None

        def provider(*, force_refresh: bool = False) -> Any:  # noqa: ARG001
            return TokenTuple("tok-duck")

        def handler(request: httpx2.Request) -> httpx2.Response:  # noqa: ARG001
            return _message_response()

        client = Anthropic(credentials=provider, http_client=httpx2.Client(transport=httpx2.MockTransport(handler)))
        with pytest.raises(AnthropicError, match="returned TokenTuple instead of an AccessToken") as exc_info:
            _send_message(client)
        assert type(exc_info.value) is AnthropicError  # not wrapped as APIConnectionError


class TestInMemoryConfig:
    @pytest.mark.respx()
    def test_oidc_federation(self, respx_mock: MockRouter, tmp_path: pathlib.Path) -> None:
        jwt_path = tmp_path / "jwt"
        jwt_path.write_text("ext-jwt")
        respx_mock.post(TOKEN_URL).mock(
            return_value=httpx2.Response(200, json={"access_token": "tok", "expires_in": 600})
        )
        provider = InMemoryConfig(
            {
                "organization_id": "org_x",
                "workspace_id": "wrkspc_x",
                "authentication": {
                    "type": "oidc_federation",
                    "federation_rule_id": "fdrl_x",
                    "service_account_id": "svac_x",
                    "identity_token": {"source": "file", "path": str(jwt_path)},
                },
            }
        )
        token = provider()
        assert token.token == "tok"
        # Federation profiles send workspace_id in the exchange body, not as a header.
        assert provider.extra_headers() == {}
        body = json.loads(cast("list[MockRequestCall]", respx_mock.calls)[0].request.content)
        assert body["federation_rule_id"] == "fdrl_x"
        assert body["organization_id"] == "org_x"
        assert body["service_account_id"] == "svac_x"
        assert body["workspace_id"] == "wrkspc_x"

    def test_identity_token_provider_override(self, respx_mock: MockRouter) -> None:
        respx_mock.post(TOKEN_URL).mock(
            return_value=httpx2.Response(200, json={"access_token": "tok", "expires_in": 600})
        )
        provider = InMemoryConfig(
            {
                "organization_id": "org_x",
                "workspace_id": "wrkspc_x",
                "authentication": {"type": "oidc_federation", "federation_rule_id": "fdrl_x"},
            },
            identity_token_provider=lambda: "programmatic-jwt",
        )
        provider()
        body = json.loads(cast("list[MockRequestCall]", respx_mock.calls)[0].request.content)
        assert body["assertion"] == "programmatic-jwt"
        # workspace_id flows through InMemoryConfig._build_workload_delegate
        # even when identity_token_provider is overridden — that branch builds
        # the delegate independently of the file-backed CredentialsFile path.
        assert body["workspace_id"] == "wrkspc_x"

    @pytest.mark.respx()
    def test_oidc_federation_no_credentials_path_no_disk_cache(
        self, respx_mock: MockRouter, tmp_path: pathlib.Path
    ) -> None:
        """Without `authentication.credentials_path`, every call exchanges
        fresh — nothing is written to disk."""
        token_route = respx_mock.post(TOKEN_URL).mock(
            return_value=httpx2.Response(200, json={"access_token": "tok", "expires_in": 600})
        )
        provider = InMemoryConfig(
            {
                "organization_id": "org_x",
                "authentication": {"type": "oidc_federation", "federation_rule_id": "fdrl_x"},
            },
            identity_token_provider=lambda: "jwt",
        )
        provider()
        provider()
        assert token_route.call_count == 2
        assert not list(tmp_path.glob("**/*.json"))

    @pytest.mark.respx()
    def test_oidc_federation_with_credentials_path_disk_cache(
        self, respx_mock: MockRouter, tmp_path: pathlib.Path
    ) -> None:
        """With `authentication.credentials_path` set, the exchanged token is
        written to that path and a second call returns it without re-exchanging."""
        creds_path = tmp_path / "cache.json"
        token_route = respx_mock.post(TOKEN_URL).mock(
            return_value=httpx2.Response(200, json={"access_token": "cached-tok", "expires_in": 600})
        )
        provider = InMemoryConfig(
            {
                "organization_id": "org_x",
                "authentication": {
                    "type": "oidc_federation",
                    "federation_rule_id": "fdrl_x",
                    "credentials_path": str(creds_path),
                },
            },
            identity_token_provider=lambda: "jwt",
        )
        assert provider().token == "cached-tok"
        assert token_route.call_count == 1
        on_disk = json.loads(creds_path.read_text())
        assert on_disk["access_token"] == "cached-tok"
        assert on_disk["type"] == "oauth_token"
        if os.name == "posix":
            assert (creds_path.stat().st_mode & 0o777) == 0o600
        # Second call hits disk cache, not network.
        assert provider().token == "cached-tok"
        assert token_route.call_count == 1

    def test_user_oauth_requires_credentials_path(self) -> None:
        with pytest.raises(AnthropicError, match="requires 'authentication.credentials_path'"):
            InMemoryConfig({"authentication": {"type": "user_oauth", "client_id": "cid"}})

    @pytest.mark.respx()
    def test_user_oauth_refresh_and_writeback(self, respx_mock: MockRouter, tmp_path: pathlib.Path) -> None:
        """user_oauth with `credentials_path` runs the refresh-token grant on
        expiry and writes the new tokens back, exactly like a file-backed
        `CredentialsFile` profile."""
        creds_path = tmp_path / "creds.json"
        creds_path.write_text(
            json.dumps(
                {
                    "type": "oauth_token",
                    "access_token": "old-tok",
                    "expires_at": int(time.time()) - 1,
                    "refresh_token": "refresh-old",
                }
            )
        )
        creds_path.chmod(0o600)
        refresh_route = respx_mock.post(TOKEN_URL).mock(
            return_value=httpx2.Response(
                200, json={"access_token": "new-tok", "expires_in": 3600, "refresh_token": "refresh-new"}
            )
        )
        provider = InMemoryConfig(
            {
                "workspace_id": "wrkspc_x",
                "authentication": {
                    "type": "user_oauth",
                    "client_id": "cid",
                    "credentials_path": str(creds_path),
                },
            }
        )
        tok = provider()
        assert tok.token == "new-tok"
        assert refresh_route.call_count == 1
        rewritten = json.loads(creds_path.read_text())
        assert rewritten["access_token"] == "new-tok"
        assert rewritten["refresh_token"] == "refresh-new"
        # workspace-id header IS set for user_oauth (federation suppresses it).
        assert provider.extra_headers() == {"anthropic-workspace-id": "wrkspc_x"}

    @pytest.mark.respx()
    def test_user_oauth_forced_refresh_uses_token_another_process_wrote(
        self, respx_mock: MockRouter, tmp_path: pathlib.Path
    ) -> None:
        """A forced refresh serves a fresh token that replaced the rejected one,
        and refreshes only when the file still holds the rejected token."""
        creds_path = tmp_path / "creds.json"

        def write_creds(access_token: str, refresh_token: str, expires_in: int = 3600) -> None:
            creds_path.write_text(
                json.dumps(
                    {
                        "type": "oauth_token",
                        "access_token": access_token,
                        "expires_at": int(time.time()) + expires_in,
                        "refresh_token": refresh_token,
                    }
                )
            )
            creds_path.chmod(0o600)

        write_creds("first", "refresh-first")
        refresh_route = respx_mock.post(TOKEN_URL).mock(
            return_value=httpx2.Response(
                200, json={"access_token": "third", "expires_in": 3600, "refresh_token": "refresh-third"}
            )
        )
        provider = InMemoryConfig(
            {"authentication": {"type": "user_oauth", "client_id": "cid", "credentials_path": str(creds_path)}}
        )
        assert provider().token == "first"

        write_creds("second", "refresh-second")
        assert provider(force_refresh=True).token == "second"
        assert refresh_route.call_count == 0

        assert provider(force_refresh=True).token == "third"
        assert refresh_route.call_count == 1

        write_creds("fourth", "refresh-fourth")
        assert provider(force_refresh=True).token == "fourth"
        assert refresh_route.call_count == 1

        write_creds("expired", "refresh-expired", expires_in=-1)
        assert provider(force_refresh=True).token == "third"
        assert refresh_route.call_count == 2

    def test_unknown_type_rejected(self) -> None:
        with pytest.raises(AnthropicError, match="Unknown authentication.type"):
            InMemoryConfig({"authentication": {"type": "something_else"}})

    def test_missing_authentication(self) -> None:
        with pytest.raises(AnthropicError, match="missing the 'authentication' object"):
            InMemoryConfig({"organization_id": "org_x"})

    def test_missing_required_fields(self) -> None:
        provider = InMemoryConfig(
            {"authentication": {"type": "oidc_federation"}},
            identity_token_provider=lambda: "j",
        )
        with pytest.raises(WorkloadIdentityError, match="federation_rule_id"):
            provider()

    def test_http_base_url_rejected(self) -> None:
        with pytest.raises(AnthropicError, match="must use https"):
            InMemoryConfig(
                {
                    "organization_id": "org_x",
                    "base_url": "http://example.com",
                    "authentication": {"type": "oidc_federation", "federation_rule_id": "fdrl_x"},
                },
                identity_token_provider=lambda: "j",
            )


async def _send_message_async(client: AsyncAnthropic) -> None:
    await client.messages.create(
        max_tokens=1,
        model="claude-opus-5-5",
        messages=[{"role": "user", "content": "hi"}],
    )


def _async_client_that_changes_authorization(login: _RevocableLogin, changed_by: str) -> AsyncAnthropic:
    async def request_hook(request: httpx2.Request) -> None:
        _move_authorization(request)

    async def response_hook(response: httpx2.Response) -> None:
        _redact_authorization(response)

    async def middleware(request: APIRequest, call_next: AsyncCallNext) -> AsyncAPIResponse[Any]:
        response = await call_next(request)
        _redact_authorization(response.http_response)
        return response

    transport_class = _MovingTransport if changed_by == "transport" else httpx2.MockTransport
    return AsyncAnthropic(
        credentials=login.provider,
        http_client=httpx2.AsyncClient(
            transport=transport_class(login.handler),
            event_hooks={
                "request": [request_hook] if changed_by == "request-hook" else [],
                "response": [response_hook] if changed_by == "response-hook" else [],
            },
        ),
        middleware=[middleware] if changed_by == "middleware" else None,
    )


@pytest.mark.usefixtures("clean_env", "no_default_creds_file")
class TestAsyncAnthropicCredentials:
    @pytest.mark.respx()
    async def test_failed_workload_retry_does_not_send_expired_bearer(self, respx_mock: MockRouter) -> None:
        messages = respx_mock.post(f"{BASE_URL}/v1/messages").mock(return_value=_message_response())
        exchange_calls: List[int] = []

        with time_machine.travel(1000, tick=False) as clock:

            def exchange(request: httpx2.Request) -> httpx2.Response:  # noqa: ARG001
                exchange_calls.append(1)
                if len(exchange_calls) in (2, 3):
                    clock.shift(16)
                    status = 401 if len(exchange_calls) == 2 else 503
                    return httpx2.Response(status, json={"error": "temporarily_unavailable"})
                token = "cached" if len(exchange_calls) == 1 else "fresh"
                return httpx2.Response(200, json={"access_token": token, "token_type": "Bearer", "expires_in": 600})

            respx_mock.post(TOKEN_URL).mock(side_effect=exchange)
            with _workload_credentials() as provider:
                async with AsyncAnthropic(credentials=provider, max_retries=0) as client:
                    await _send_message_async(client)
                    clock.move_to(1569)  # Model two 16s exchanges with 31s left, within the default 30s timeout.
                    with pytest.raises(WorkloadIdentityError) as exc:
                        await _send_message_async(client)
                    assert exc.value.status_code == 503
                    assert len(exchange_calls) == 3
                    assert messages.call_count == 1

                    await _send_message_async(client)
                    assert len(exchange_calls) == 4
                    calls = cast("list[MockRequestCall]", messages.calls)
                    assert [call.request.headers["Authorization"] for call in calls] == [
                        "Bearer cached",
                        "Bearer fresh",
                    ]

    @pytest.mark.respx()
    @pytest.mark.parametrize("refresh_delay", [59, 60, 61])
    async def test_advisory_failure_checks_expiry_before_sending(
        self, respx_mock: MockRouter, refresh_delay: int
    ) -> None:
        _mock_messages_endpoint(respx_mock)
        calls: List[int] = []
        failure = WorkloadIdentityError("token service unavailable")

        with time_machine.travel(1000, tick=False) as clock:

            async def provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
                calls.append(1)
                if len(calls) == 1:
                    return AccessToken("cached", expires_at=1600)
                if len(calls) == 2:
                    clock.shift(refresh_delay)
                    raise failure
                return AccessToken("fresh", expires_at=2200)

            async with AsyncAnthropic(credentials=provider, max_retries=0) as client:
                await _send_message_async(client)
                clock.move_to(1540)
                if refresh_delay < 60:
                    await _send_message_async(client)
                    assert _bearer_tokens(respx_mock) == ["cached", "cached"]
                else:
                    with pytest.raises(WorkloadIdentityError) as exc:
                        await _send_message_async(client)
                    assert exc.value is failure
                    assert _bearer_tokens(respx_mock) == ["cached"]

                await _send_message_async(client)
                assert _bearer_tokens(respx_mock)[-1] == "fresh"
                assert len(calls) == 3

    @pytest.mark.respx()
    async def test_workspace_id_header_from_config(
        self, respx_mock: MockRouter, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        clean_env.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path))
        _write_profile(
            tmp_path,
            "default",
            {"type": "external", "workspace_id": "wrkspc_01abc"},
            {"access_token": "sk-ant-oat01-file"},
        )

        _mock_messages_endpoint(respx_mock)

        client = AsyncAnthropic()
        await _send_message_async(client)
        await client.messages.create(
            max_tokens=1,
            model="claude-opus-5-5",
            messages=[{"role": "user", "content": "hi"}],
            workspace_id="wrkspc_req",
        )

        calls = cast("list[MockRequestCall]", respx_mock.calls)
        assert calls[0].request.headers["anthropic-workspace-id"] == "wrkspc_01abc"
        assert calls[1].request.headers["anthropic-workspace-id"] == "wrkspc_req"

    @pytest.mark.respx()
    async def test_async_static_token(self, respx_mock: MockRouter) -> None:
        _mock_messages_endpoint(respx_mock)
        client = AsyncAnthropic(credentials=StaticToken("async-bearer"))
        await _send_message_async(client)
        req = cast("list[MockRequestCall]", respx_mock.calls)[0].request
        assert req.headers["Authorization"] == "Bearer async-bearer"
        assert OAUTH_API_BETA_HEADER in req.headers["anthropic-beta"]

    @pytest.mark.respx()
    async def test_async_workload_identity_exchange(self, respx_mock: MockRouter) -> None:
        """Async client exchanges the OIDC JWT via the token endpoint and
        attaches the resulting Bearer token to the request."""
        _mock_token_endpoint(respx_mock)
        _mock_messages_endpoint(respx_mock)
        client = AsyncAnthropic(
            credentials=WorkloadIdentityCredentials(
                identity_token_provider=lambda: "ext-jwt",
                federation_rule_id="fdrl_01abc",
                organization_id="org-uuid",
            ),
        )
        await _send_message_async(client)
        msg_calls = [
            c for c in cast("list[MockRequestCall]", respx_mock.calls) if str(c.request.url).endswith("/v1/messages")
        ]
        assert len(msg_calls) == 1
        assert msg_calls[0].request.headers["Authorization"] == "Bearer sk-ant-oat01-test"

    @pytest.mark.respx()
    @pytest.mark.parametrize(("base_url", "shown"), _UNREACHABLE_BASE_URLS)
    async def test_async_unreachable_token_endpoint_error_leaves_out_url_with_password(
        self, respx_mock: MockRouter, base_url: str, shown: str
    ) -> None:
        respx_mock.route().mock(side_effect=httpx2.ConnectError("network down"))
        client = AsyncAnthropic(credentials=_workload_credentials(), base_url=base_url, max_retries=0)
        with pytest.raises(WorkloadIdentityError) as exc_info:
            await _send_message_async(client)
        assert str(exc_info.value) == f"Failed to reach token endpoint {shown}: network down"
        assert isinstance(exc_info.value, APIConnectionError)
        assert not exc_info.value.request.url.userinfo

    @pytest.mark.respx()
    @pytest.mark.parametrize("auth_type", ["oidc_federation", "user_oauth"])
    async def test_async_token_request_that_loses_its_connection_raises_connection_error(
        self, respx_mock: MockRouter, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path, auth_type: str
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", low_retry_timeout)
        error = httpx2.RemoteProtocolError("Server disconnected without sending a response.")
        token_route = respx_mock.post(TOKEN_URL).mock(side_effect=error)
        client = AsyncAnthropic(credentials=_credentials_that_need_a_token_request(auth_type, tmp_path), max_retries=1)

        with pytest.raises(APIConnectionError) as exc_info:
            await _send_message_async(client)

        assert exc_info.value.__cause__ is error
        assert isinstance(exc_info.value, WorkloadIdentityError)
        assert exc_info.value.request.url == TOKEN_URL
        assert token_route.call_count == 2

    @pytest.mark.respx()
    @pytest.mark.parametrize("auth_type", ["oidc_federation", "user_oauth"])
    async def test_async_refused_token_request_is_not_a_connection_error(
        self, respx_mock: MockRouter, tmp_path: pathlib.Path, auth_type: str
    ) -> None:
        token_route = respx_mock.post(TOKEN_URL).mock(
            return_value=httpx2.Response(400, json={"error": "invalid_grant"})
        )
        client = AsyncAnthropic(credentials=_credentials_that_need_a_token_request(auth_type, tmp_path))

        with pytest.raises(WorkloadIdentityError) as exc_info:
            await _send_message_async(client)

        assert not isinstance(exc_info.value, APIConnectionError)
        assert token_route.call_count == 1

    @pytest.mark.respx(assert_all_called=False)
    @pytest.mark.parametrize("base_url", _LOOPBACK_LOOKALIKE_BASE_URLS)
    async def test_async_http_base_url_that_only_starts_like_loopback_gets_no_request(
        self, respx_mock: MockRouter, base_url: str
    ) -> None:
        route = respx_mock.route().mock(side_effect=httpx2.ConnectError("network down"))
        with pytest.raises(CredentialsError, match="base_url must use https"):
            await _send_message_async(AsyncAnthropic(credentials=_workload_credentials(), base_url=base_url))
        assert not route.called

    @pytest.mark.respx()
    @pytest.mark.parametrize(("base_url", "host"), _LOOPBACK_BASE_URLS)
    async def test_async_http_loopback_base_url_gets_the_exchange(
        self, respx_mock: MockRouter, base_url: str, host: str
    ) -> None:
        _mock_deployment(respx_mock, base_url, "tok")
        await _send_message_async(AsyncAnthropic(credentials=_workload_credentials(), base_url=base_url))
        exchange = cast("list[MockRequestCall]", respx_mock.calls)[0].request
        assert (exchange.url.scheme, exchange.url.host) == ("http", host)
        assert json.loads(exchange.content)["assertion"] == "ext-jwt"

    @pytest.mark.respx()
    async def test_async_copy_with_different_base_url_exchanges_per_client(self, respx_mock: MockRouter) -> None:
        """Async mirror of the sync test: `copy(base_url=...)` leaves the
        parent exchanging at, and presenting tokens from, its own host."""
        _mock_deployment(respx_mock, BASE_URL, "tok-primary")
        _mock_deployment(respx_mock, OTHER_BASE_URL, "tok-other")
        parent = AsyncAnthropic(credentials=_workload_credentials())
        child = parent.copy(base_url=OTHER_BASE_URL)

        await _send_message_async(child)
        await _send_message_async(parent)

        _assert_exchanged_and_called_own_deployment(respx_mock, OTHER_BASE_URL, "tok-other")
        _assert_exchanged_and_called_own_deployment(respx_mock, BASE_URL, "tok-primary")

    @pytest.mark.respx()
    async def test_async_copy_with_same_base_url_shares_token_exchange(self, respx_mock: MockRouter) -> None:
        _mock_deployment(respx_mock, BASE_URL, "tok-primary")
        parent = AsyncAnthropic(credentials=_workload_credentials())
        child = parent.copy(base_url=BASE_URL)
        assert child.credentials is parent.credentials

        await _send_message_async(child)
        await _send_message_async(parent)

        requests = _requests_to(respx_mock, BASE_URL)
        assert [str(r.url) for r in requests] == [TOKEN_URL, f"{BASE_URL}/v1/messages", f"{BASE_URL}/v1/messages"]
        assert all(r.headers["Authorization"] == "Bearer tok-primary" for r in requests[1:])

    @pytest.mark.respx()
    async def test_async_authorized_user_refresh_flow(
        self,
        respx_mock: MockRouter,
        tmp_path: pathlib.Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Async client calling a CredentialsFile(authorized_user) provider: the
        blocking refresh_token POST runs on the worker thread via asyncify."""
        monkeypatch.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        _write_profile(
            tmp_path,
            "default",
            {"type": "authorized_user", "client_id": "cid"},
            {"access_token": "old", "expires_at": int(time.time()) - 1, "refresh_token": "rt"},
        )
        respx_mock.post(TOKEN_URL).mock(
            return_value=httpx2.Response(200, json={"access_token": "refreshed", "expires_in": 3600})
        )
        _mock_messages_endpoint(respx_mock)
        client = AsyncAnthropic(credentials=CredentialsFile())
        await _send_message_async(client)
        msg_calls = [
            c for c in cast("list[MockRequestCall]", respx_mock.calls) if str(c.request.url).endswith("/v1/messages")
        ]
        assert msg_calls[0].request.headers["Authorization"] == "Bearer refreshed"

    @pytest.mark.respx()
    async def test_async_concurrent_requests_single_flight(self, respx_mock: MockRouter) -> None:
        """Concurrent async requests sharing a TokenCache cause at most one
        provider call — the single-flight guarantee holds across async workers."""
        _mock_messages_endpoint(respx_mock)
        calls: List[int] = []

        def provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            calls.append(1)
            time.sleep(0.05)  # widen the window for racing workers
            return AccessToken(token=f"tok-{len(calls)}", expires_at=None)

        import asyncio

        client = AsyncAnthropic(credentials=provider)
        await asyncio.gather(*(_send_message_async(client) for _ in range(8)))
        # Exactly one provider call across eight concurrent requests.
        assert len(calls) == 1

    @pytest.mark.respx()
    async def test_async_401_invalidates_and_retries_once(self, respx_mock: MockRouter) -> None:
        """Async client 401 behavior mirrors sync: invalidate the cache and
        retry the current request once with a freshly minted token."""
        respx_mock.post(f"{BASE_URL}/v1/messages").mock(
            return_value=httpx2.Response(401, json={"error": "unauthorized"}),
        )
        provider_calls: List[str] = []

        def provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            provider_calls.append("called")
            return AccessToken(token=f"tok-{len(provider_calls)}", expires_at=None)

        client = AsyncAnthropic(credentials=provider, max_retries=2)
        with pytest.raises(anthropic.AuthenticationError):
            await _send_message_async(client)
        assert len(provider_calls) == 2

    async def test_async_late_401_for_replaced_token_does_not_refresh_again(self) -> None:
        """Async mirror of the sync test."""
        provider_calls: list[bool] = []
        bearers: list[str] = []

        def provider(*, force_refresh: bool = False) -> AccessToken:
            provider_calls.append(force_refresh)
            return AccessToken(token=f"tok-{len(provider_calls)}", expires_at=None)

        async def handler(request: httpx2.Request) -> httpx2.Response:
            bearers.append(request.headers["Authorization"])
            if request.headers["Authorization"] != "Bearer tok-1":
                return _message_response()
            if len(bearers) == 1:
                # A second request refreshes before the first one's 401 arrives.
                await _send_message_async(client)
            return httpx2.Response(401, json={"error": "revoked"}, headers={"retry-after-ms": "1"})

        client = AsyncAnthropic(
            credentials=provider, http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(handler))
        )

        await _send_message_async(client)

        assert provider_calls == [False, True]
        assert bearers == ["Bearer tok-1", "Bearer tok-1", "Bearer tok-2", "Bearer tok-2"]

    async def test_async_late_401_forces_refresh_for_per_request_tokens(self) -> None:
        """Async mirror of the sync test."""
        forced: list[bool] = []
        bearers: list[str] = []

        def provider(*, force_refresh: bool = False) -> AccessToken:
            forced.append(force_refresh)
            prefix = "good" if any(forced) else "bad"
            return AccessToken(token=f"{prefix}-{len(forced)}", expires_at=0)

        async def handler(request: httpx2.Request) -> httpx2.Response:
            bearers.append(request.headers["Authorization"])
            if len(bearers) == 1:
                await _send_message_async(client)
                return httpx2.Response(401, json={"error": "revoked"}, headers={"retry-after-ms": "1"})
            return _message_response()

        client = AsyncAnthropic(
            credentials=provider, http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(handler))
        )

        await _send_message_async(client)

        assert forced == [False, False, True]

    @pytest.mark.parametrize("changed_by", _AUTHORIZATION_CHANGED_BY)
    async def test_async_401_refreshes_when_authorization_was_changed_on_the_request(self, changed_by: str) -> None:
        """Async mirror of the sync test."""
        login = _RevocableLogin()
        client = _async_client_that_changes_authorization(login, changed_by)
        await _send_message_async(client)
        login.valid = "tok-2"

        await _send_message_async(client)
        await _send_message_async(client)

        assert login.forced == [False, True]

    async def test_async_401_refreshes_on_the_next_call_when_max_retries_is_zero(self) -> None:
        login = _RevocableLogin()
        transport = httpx2.MockTransport(login.handler)
        client = AsyncAnthropic(
            credentials=login.provider, http_client=httpx2.AsyncClient(transport=transport), max_retries=0
        )
        await _send_message_async(client)
        login.valid = "tok-2"

        with pytest.raises(anthropic.AuthenticationError):
            await _send_message_async(client)
        assert login.forced == [False]

        await _send_message_async(client)
        assert login.forced == [False, True]

    @pytest.mark.parametrize("header", ["Authorization", "X-Api-Key"])
    async def test_async_401_for_a_request_with_its_own_credential_keeps_the_cached_token(self, header: str) -> None:
        login = _RevocableLogin()
        client = AsyncAnthropic(
            credentials=login.provider, http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(login.handler))
        )
        await _send_message_async(client)

        with pytest.raises(anthropic.AuthenticationError):
            await _send_message_async(client.with_options(default_headers={header: "Bearer other"}))
        await _send_message_async(client)

        assert login.forced == [False]

    async def test_async_close_cascades_to_credentials(self) -> None:
        """AsyncAnthropic.close() cascades to self.credentials.close()."""

        class TrackedProvider:
            closed = False

            def __call__(self, *, force_refresh: bool = False) -> AccessToken:  # noqa: ARG002
                return AccessToken(token="t", expires_at=None)

            def close(self) -> None:
                self.closed = True

        tracked = TrackedProvider()
        client = AsyncAnthropic(credentials=tracked)
        await client.close()
        assert tracked.closed

    async def test_async_aclose_via_context_manager(self) -> None:
        """`async with AsyncAnthropic(...)` exits cleanly and cascades close."""

        class TrackedProvider:
            closed = False

            def __call__(self, *, force_refresh: bool = False) -> AccessToken:  # noqa: ARG002
                return AccessToken(token="t", expires_at=None)

            def close(self) -> None:
                self.closed = True

        tracked = TrackedProvider()
        async with AsyncAnthropic(credentials=tracked) as _client:
            pass
        assert tracked.closed

    @pytest.mark.respx()
    async def test_async_max_retries_zero_honored_on_401(self, respx_mock: MockRouter) -> None:
        """max_retries=0 means a 401 surfaces immediately — no implicit retry."""
        respx_mock.post(f"{BASE_URL}/v1/messages").mock(
            return_value=httpx2.Response(401, json={"error": "unauthorized"}),
        )
        client = AsyncAnthropic(credentials=StaticToken("t"), max_retries=0)
        with pytest.raises(anthropic.AuthenticationError):
            await _send_message_async(client)
        # Exactly one request attempt, not two.
        assert len(cast("list[MockRequestCall]", respx_mock.calls)) == 1

    async def test_async_workload_identity_error_propagates_through_request_flow(self) -> None:
        """Async counterpart of the sync regression test: a WorkloadIdentityError
        raised by the credential provider must bubble out of the async
        messages.create() as-is, not wrapped in APIConnectionError, and must
        not trigger retries."""
        provider_calls: List[str] = []

        def failing_provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            provider_calls.append("called")
            raise WorkloadIdentityError(
                "simulated 403",
                status_code=403,
                body={"error": {"type": "permission_error", "message": "Permission denied"}},
            )

        client = AsyncAnthropic(credentials=failing_provider, max_retries=3)
        with pytest.raises(WorkloadIdentityError) as exc_info:
            await _send_message_async(client)
        assert exc_info.value.status_code == 403
        body = cast("Dict[str, Any]", exc_info.value.body)
        assert body["error"]["type"] == "permission_error"
        assert len(provider_calls) == 1


def _bearer_tokens(respx_mock: MockRouter) -> List[str]:
    """The token on each HTTP request so far, in order."""
    return [c.request.headers["Authorization"].split(" ")[1] for c in cast("list[MockRequestCall]", respx_mock.calls)]


async def _async_provider_function(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
    return AccessToken("t")


class _AsyncProviderObject:
    async def __call__(self, *, force_refresh: bool = False) -> AccessToken:  # noqa: ARG002
        return AccessToken("t")

    async def method(self, *, force_refresh: bool = False) -> AccessToken:  # noqa: ARG002
        return AccessToken("t")


@pytest.mark.usefixtures("clean_env", "no_default_creds_file")
class TestAsyncAccessTokenProvider:
    @pytest.mark.parametrize(
        "shape",
        [
            _async_provider_function,
            functools.partial(_async_provider_function),
            _AsyncProviderObject(),
            functools.partial(_AsyncProviderObject()),
            functools.partial(functools.partial(_AsyncProviderObject())),
            _AsyncProviderObject().method,
        ],
        ids=[
            "function",
            "partial-of-function",
            "callable-object",
            "partial-of-callable-object",
            "nested-partial",
            "bound-method",
        ],
    )
    def test_detection(self, shape: Callable[..., Any]) -> None:
        assert is_async_token_provider(shape)
        with pytest.raises(TypeError, match="use `AsyncAnthropic` instead"):
            Anthropic(credentials=shape)  # pyright: ignore[reportArgumentType]

    @pytest.mark.parametrize(
        "shape",
        [CountingProvider([]), lambda: AccessToken("t"), functools.partial(CountingProvider([]))],
        ids=["callable-object", "lambda", "partial-of-callable-object"],
    )
    def test_sync_providers_are_not_detected_as_async(self, shape: Callable[..., Any]) -> None:
        assert not is_async_token_provider(shape)

    @pytest.mark.respx()
    async def test_partial_of_a_callable_object_is_awaited(self, respx_mock: MockRouter) -> None:
        _mock_messages_endpoint(respx_mock)

        class Provider:
            async def __call__(self, token: str, *, force_refresh: bool = False) -> AccessToken:  # noqa: ARG002
                return AccessToken(token)

        await _send_message_async(AsyncAnthropic(credentials=functools.partial(Provider(), "tok")))
        assert _bearer_tokens(respx_mock) == ["tok"]

    @pytest.mark.respx()
    async def test_sync_provider_runs_off_the_event_loop_thread(self, respx_mock: MockRouter) -> None:
        _mock_messages_endpoint(respx_mock)
        provider_threads: List[int] = []

        def provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            provider_threads.append(threading.get_ident())
            return AccessToken("tok")

        await _send_message_async(AsyncAnthropic(credentials=provider))
        assert provider_threads and provider_threads != [threading.get_ident()]

    async def test_sync_callable_returning_a_coroutine_is_rejected(self) -> None:
        """`lambda: fetch()` is a sync provider that hands back a coroutine. It fails before any request is sent."""
        coroutines: List[Any] = []

        def provider(*, force_refresh: bool = False) -> Any:  # noqa: ARG001
            coroutines.append(_async_provider_function())
            return coroutines[-1]

        with pytest.raises(AnthropicError, match="pass the `async def` function itself"):
            await _send_message_async(AsyncAnthropic(credentials=provider))
        assert coroutines[0].cr_frame is None, "the coroutine should have been closed"

    @pytest.mark.respx()
    async def test_awaited_on_the_running_loop_and_cached(self, respx_mock: MockRouter) -> None:
        _mock_messages_endpoint(respx_mock)
        loops: List[asyncio.AbstractEventLoop] = []

        async def provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            loops.append(asyncio.get_running_loop())
            return AccessToken("tok", expires_at=int(time.time()) + 3600)

        client = AsyncAnthropic(credentials=provider)
        await _send_message_async(client)
        await _send_message_async(client)
        assert loops == [asyncio.get_running_loop()]
        assert _bearer_tokens(respx_mock) == ["tok", "tok"]

    async def test_called_again_after_expiry(self) -> None:
        clock = FakeClock(1000)
        calls: List[int] = []

        async def provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            calls.append(1)
            return AccessToken(f"tok-{len(calls)}", expires_at=int(clock.now) + 600)

        cache = TokenCache(provider, time_source=clock)
        assert await cache.async_get_token() == "tok-1"
        clock.now += 601
        assert await cache.async_get_token() == "tok-2"
        assert await cache.async_get_token() == "tok-2"

    @pytest.mark.respx()
    async def test_401_invalidates_and_retries_with_new_token(self, respx_mock: MockRouter) -> None:
        """A provider that takes no arguments still works, on the first call and on the retry after a 401."""
        respx_mock.post(f"{BASE_URL}/v1/messages").mock(
            side_effect=[
                httpx2.Response(401, json={"error": "unauthorized"}, headers={"retry-after-ms": "1"}),
                _message_response(),
            ]
        )
        calls: List[int] = []

        async def provider() -> AccessToken:
            calls.append(1)
            return AccessToken(f"tok-{len(calls)}")

        await _send_message_async(AsyncAnthropic(credentials=provider))  # pyright: ignore[reportArgumentType]
        assert _bearer_tokens(respx_mock) == ["tok-1", "tok-2"]

    @pytest.mark.respx()
    async def test_401_retry_passes_force_refresh(self, respx_mock: MockRouter) -> None:
        respx_mock.post(f"{BASE_URL}/v1/messages").mock(
            side_effect=[
                httpx2.Response(401, json={"error": "unauthorized"}, headers={"retry-after-ms": "1"}),
                _message_response(),
                _message_response(),
            ]
        )
        force_seen: List[bool] = []

        async def provider(*, force_refresh: bool = False) -> AccessToken:
            force_seen.append(force_refresh)
            return AccessToken(f"tok-{len(force_seen)}")

        client = AsyncAnthropic(credentials=provider)
        await _send_message_async(client)
        await _send_message_async(client)
        assert force_seen == [False, True]
        assert _bearer_tokens(respx_mock) == ["tok-1", "tok-2", "tok-2"]

    async def test_zero_arg_provider_behind_a_decorator_or_call_method(self) -> None:
        """`inspect.signature` follows `functools.wraps`, so it sees that the wrapped function takes no arguments."""

        def passthrough(fn: Callable[..., Any]) -> Callable[..., Any]:
            @functools.wraps(fn)
            async def wrapper(*args: Any, **kwargs: Any) -> Any:
                return await fn(*args, **kwargs)

            return wrapper

        @passthrough
        async def decorated() -> AccessToken:
            return AccessToken("decorated", expires_at=0)

        class ZeroArgCall:
            async def __call__(self) -> AccessToken:
                return AccessToken("object", expires_at=0)

        for provider, token in ((decorated, "decorated"), (ZeroArgCall(), "object")):
            cache = TokenCache(provider)  # pyright: ignore[reportArgumentType]
            assert await cache.async_get_token() == token
            cache.invalidate()
            assert await cache.async_get_token() == token

    async def test_next_force_preserved_on_provider_failure(self) -> None:
        force_seen: List[bool] = []

        async def provider(*, force_refresh: bool = False) -> AccessToken:
            force_seen.append(force_refresh)
            if len(force_seen) == 1:
                raise RuntimeError("transient")
            return AccessToken("ok")

        cache = TokenCache(provider)
        cache.invalidate()
        with pytest.raises(RuntimeError):
            await cache.async_get_token()
        assert await cache.async_get_token() == "ok"
        assert force_seen == [True, True]

    async def test_next_force_preserved_when_provider_returns_non_token(self) -> None:
        force_seen: List[bool] = []
        results = iter([AccessToken("a"), None, AccessToken("b")])

        async def provider(*, force_refresh: bool = False) -> AccessToken:
            force_seen.append(force_refresh)
            return cast(AccessToken, next(results))

        cache = TokenCache(provider)
        assert await cache.async_get_token() == "a"
        cache.invalidate()
        with pytest.raises(AnthropicError, match="credentials provider returned"):
            await cache.async_get_token()
        assert await cache.async_get_token() == "b"
        assert force_seen == [False, True, True]

    async def test_per_request_mode_still_forces_after_invalidate(self) -> None:
        force_seen: List[bool] = []

        async def provider(*, force_refresh: bool = False) -> AccessToken:
            force_seen.append(force_refresh)
            return AccessToken(f"tok-{len(force_seen)}", expires_at=0)

        cache = TokenCache(provider)
        await cache.async_get_token()
        await cache.async_get_token()
        cache.invalidate()
        await cache.async_get_token()
        await cache.async_get_token()
        assert force_seen == [False, False, True, False]

    async def test_concurrent_invalidate_survives_non_forced_call(self) -> None:
        """An invalidate() that lands during a non-forced call still forces the next call."""
        force_seen: List[bool] = []

        async def provider(*, force_refresh: bool = False) -> AccessToken:
            force_seen.append(force_refresh)
            if len(force_seen) == 2:
                cache.invalidate()  # simulates another request's 401 arriving now
            return AccessToken(f"tok-{len(force_seen)}", expires_at=0)

        cache = TokenCache(provider)
        await cache.async_get_token()  # switch to per-request mode
        await cache.async_get_token()
        await cache.async_get_token()
        assert force_seen == [False, False, True]

    async def test_unforced_result_is_not_cached_after_a_concurrent_invalidate(self) -> None:
        force_seen: List[bool] = []

        async def provider(*, force_refresh: bool = False) -> AccessToken:
            force_seen.append(force_refresh)
            if len(force_seen) == 1:
                cache.invalidate()  # simulates another request's 401 arriving now
            return AccessToken(f"tok-{len(force_seen)}")

        cache = TokenCache(provider)
        assert await cache.async_get_token() == "tok-1"
        assert await cache.async_get_token() == "tok-2"
        assert await cache.async_get_token() == "tok-2"
        assert force_seen == [False, True]

    async def test_one_forced_call_per_invalidate_in_per_request_mode(self) -> None:
        """P0 is a per-request call that starts before invalidate() and finishes after it."""
        force_seen: List[bool] = []
        p0_in, p0_release, leader_in, release_leader = (asyncio.Event() for _ in range(4))

        async def provider(*, force_refresh: bool = False) -> AccessToken:
            force_seen.append(force_refresh)
            n = len(force_seen)
            if n == 2:  # P0
                p0_in.set()
                await p0_release.wait()
            elif force_refresh:
                leader_in.set()
                await release_leader.wait()
            return AccessToken(f"tok-{n}", expires_at=0)

        cache = TokenCache(provider)
        assert await cache.async_get_token() == "tok-1"  # per-request mode
        p0 = asyncio.ensure_future(cache.async_get_token())
        await asyncio.wait_for(p0_in.wait(), timeout=2)
        cache.invalidate()
        leader = asyncio.ensure_future(cache.async_get_token())
        await asyncio.wait_for(leader_in.wait(), timeout=2)  # the forced call is in flight
        p0_release.set()
        assert await asyncio.wait_for(p0, timeout=2) == "tok-2"  # P0 still uses its own token for its request
        others = [asyncio.ensure_future(cache.async_get_token()) for _ in range(5)]
        await asyncio.sleep(0)  # let them find the refresh in flight
        assert not any(task.done() for task in others)
        assert len(force_seen) == 3  # none of them has called the provider
        release_leader.set()
        assert await asyncio.wait_for(leader, timeout=2) == "tok-3"
        assert sorted(await asyncio.wait_for(asyncio.gather(*others), timeout=2)) == [f"tok-{n}" for n in range(4, 9)]
        assert force_seen == [False, False, True, False, False, False, False, False]

    async def test_concurrent_cold_calls_share_one_provider_call(self) -> None:
        calls: List[int] = []

        async def provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            calls.append(1)
            await asyncio.sleep(0.05)  # long enough for the other callers to need the token too
            return AccessToken("tok")

        cache = TokenCache(provider)
        assert await asyncio.gather(*(cache.async_get_token() for _ in range(8))) == ["tok"] * 8
        assert calls == [1]

    async def test_zero_expiry_token_is_not_reused(self) -> None:
        clock = FakeClock(1000)
        calls: List[int] = []

        async def provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            calls.append(1)
            return AccessToken(f"tok-{len(calls)}", expires_at=0 if len(calls) < 3 else 1000 + 600)

        cache = TokenCache(provider, time_source=clock)
        assert [await cache.async_get_token() for _ in range(4)] == ["tok-1", "tok-2", "tok-3", "tok-3"]

    @pytest.mark.respx()
    async def test_zero_expiry_tokens_are_fetched_concurrently(self, respx_mock: MockRouter) -> None:
        """Requests don't queue behind each other for a token that can't be shared."""
        _mock_messages_endpoint(respx_mock)
        calls: List[int] = []
        all_three_fetching = asyncio.Event()

        async def provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            calls.append(1)
            n = len(calls)
            if n == 4:
                all_three_fetching.set()
            if n > 1:
                await asyncio.wait_for(all_three_fetching.wait(), timeout=2)  # times out if they queued
            return AccessToken(f"tok-{n}", expires_at=0)

        client = AsyncAnthropic(credentials=provider)
        await _send_message_async(client)
        await asyncio.gather(*(_send_message_async(client) for _ in range(3)))
        assert sorted(_bearer_tokens(respx_mock)) == ["tok-1", "tok-2", "tok-3", "tok-4"]

    async def test_advisory_failure_serves_cached_and_mandatory_failure_raises(self) -> None:
        clock = FakeClock(1000)
        calls: List[int] = []

        async def provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            calls.append(1)
            if len(calls) > 1:
                raise AnthropicError("token service unavailable")
            return AccessToken("a", expires_at=1000 + 600)

        cache = TokenCache(provider, time_source=clock)
        assert await cache.async_get_token() == "a"
        clock.now = 1000 + 600 - 60  # advisory window
        assert await cache.async_get_token() == "a"
        clock.now = 1000 + 600 - 10  # mandatory window
        with pytest.raises(AnthropicError, match="unavailable"):
            await cache.async_get_token()
        assert len(calls) == 3

    async def test_cancelled_leader_releases_waiters(self) -> None:
        calls: List[int] = []
        first_call_started = asyncio.Event()

        async def provider(*, force_refresh: bool = False) -> AccessToken:  # noqa: ARG001
            calls.append(1)
            if len(calls) == 1:
                first_call_started.set()
                await asyncio.sleep(3600)
            return AccessToken("tok")

        cache = TokenCache(provider)
        leader = asyncio.ensure_future(cache.async_get_token())
        await asyncio.wait_for(first_call_started.wait(), timeout=2)
        waiter = asyncio.ensure_future(cache.async_get_token())
        await asyncio.sleep(0)  # let the waiter find the refresh in flight
        assert not waiter.done() and len(calls) == 1
        leader.cancel()
        assert await asyncio.wait_for(waiter, timeout=2) == "tok"
        with pytest.raises(asyncio.CancelledError):
            await leader
        assert len(calls) == 2

    async def test_provider_must_return_an_access_token(self) -> None:
        async def provider(*, force_refresh: bool = False) -> Any:  # noqa: ARG001
            return {"token": "t"}

        with pytest.raises(AnthropicError, match="returned dict instead of an AccessToken"):
            await TokenCache(provider).async_get_token()

    async def test_close_awaits_aclose(self) -> None:
        closed: List[str] = []

        class Provider(_AsyncProviderObject):
            async def aclose(self) -> None:
                closed.append("aclose")

            def close(self) -> None:
                closed.append("close")

        await AsyncAnthropic(credentials=Provider()).close()
        assert closed == ["aclose"], "aclose() wins when a provider has both hooks"

    async def test_close_awaits_an_async_close(self) -> None:
        closed: List[str] = []

        class Provider(_AsyncProviderObject):
            async def close(self) -> None:
                closed.append("close")

        async with AsyncAnthropic(credentials=Provider()):
            pass
        assert closed == ["close"]

    async def test_close_tolerates_hooks_that_return_nothing_to_await(self) -> None:
        """A `Mock` has every attribute, so on Python < 3.12 it looks like it has `aclose()`."""
        closed: List[str] = []

        class SyncAclose(_AsyncProviderObject):
            def aclose(self) -> None:
                closed.append("aclose")

        await AsyncAnthropic(credentials=SyncAclose()).close()
        await AsyncAnthropic(credentials=MagicMock(return_value=AccessToken("t"))).close()
        assert closed == ["aclose"]

    async def test_close_reaches_a_partial_wrapped_provider(self) -> None:
        closed: List[str] = []

        class Provider:
            async def __call__(self, tag: str, *, force_refresh: bool = False) -> AccessToken:  # noqa: ARG002
                return AccessToken(tag)

            async def aclose(self) -> None:
                closed.append("aclose")

        await AsyncAnthropic(credentials=functools.partial(Provider(), "t")).close()
        assert closed == ["aclose"]

    @pytest.mark.parametrize("in_a_partial", [False, True], ids=["bare", "partial"])
    def test_sync_client_rejects_an_async_close(self, in_a_partial: bool) -> None:
        class Provider(CountingProvider):
            async def close(self) -> None:
                pass

        provider = Provider([])
        with pytest.raises(TypeError, match=r"`async def close\(\)`; use `AsyncAnthropic` instead"):
            Anthropic(credentials=functools.partial(provider) if in_a_partial else provider)

    @pytest.mark.parametrize("in_a_partial", [False, True], ids=["bare", "partial"])
    def test_sync_client_calls_close_and_ignores_aclose(self, in_a_partial: bool) -> None:
        closed: List[str] = []

        class Provider(CountingProvider):
            def close(self) -> None:
                closed.append("close")

            async def aclose(self) -> None:
                closed.append("aclose")

        provider = Provider([])
        Anthropic(credentials=functools.partial(provider) if in_a_partial else provider).close()
        assert closed == ["close"]

    def test_sync_client_accepts_a_provider_that_only_has_aclose(self) -> None:
        """As on the sync client before async providers existed: `aclose()` is not its hook, so it is left alone."""
        closed: List[str] = []

        class Provider(CountingProvider):
            async def aclose(self) -> None:
                closed.append("aclose")

        Anthropic(credentials=Provider([])).close()
        assert closed == []


@pytest.mark.usefixtures("clean_env", "no_default_creds_file")
class TestTypedCredentialErrors:
    """Every exit point in the credentials subsystem raises an `AnthropicError`
    (or subclass). Anything outside that hierarchy is wrapped as
    `APIConnectionError` and retried by the base client's `except Exception`
    handler, hiding the real cause and amplifying load.
    """

    def test_invalid_profile_name_raises_anthropic_error(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        clean_env.setenv("ANTHROPIC_PROFILE", "work/dev")
        with pytest.raises(AnthropicError, match="ANTHROPIC_PROFILE"):
            Anthropic()

    def test_profile_name_with_dot_prefix_raises_anthropic_error(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        clean_env.setenv("ANTHROPIC_PROFILE", ".hidden")
        with pytest.raises(AnthropicError, match="start with a dot"):
            Anthropic()

    def test_http_base_url_on_workload_provider_raises_anthropic_error(self) -> None:
        creds = WorkloadIdentityCredentials(
            identity_token_provider=lambda: "jwt",
            federation_rule_id="fdrl_x",
            organization_id="org_x",
        )
        with pytest.raises(AnthropicError, match="https"):
            creds.bind_base_url("http://evil.example/")

    def test_http_base_url_in_config_file_raises_anthropic_error(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        _write_profile(
            tmp_path,
            "default",
            {
                "base_url": "http://api.example/",
                "authentication": {"type": "user_oauth"},
            },
            {"access_token": "tok"},
        )
        with pytest.raises(AnthropicError, match="https"):
            CredentialsFile("default")()

    def test_identity_token_file_permission_error_raises_anthropic_error(self, tmp_path: pathlib.Path) -> None:
        if os.name != "posix":
            pytest.skip("chmod semantics only apply on POSIX")
        if os.geteuid() == 0:
            pytest.skip("root bypasses POSIX mode bits")
        f = tmp_path / "token"
        f.write_text("jwt")
        f.chmod(0o000)
        try:
            provider = IdentityTokenFile(f)
            with pytest.raises(IdentityTokenFileError, match="not readable|Permission") as exc_info:
                provider()
            assert exc_info.value.path == f
        finally:
            f.chmod(0o600)

    def test_identity_token_file_directory_raises_anthropic_error(self, tmp_path: pathlib.Path) -> None:
        provider = IdentityTokenFile(tmp_path)
        with pytest.raises(IdentityTokenFileError) as exc_info:
            provider()
        assert exc_info.value.path == tmp_path
        assert isinstance(exc_info.value.__cause__, OSError)

    def test_identity_token_file_binary_content_raises_anthropic_error(self, tmp_path: pathlib.Path) -> None:
        f = tmp_path / "token"
        f.write_bytes(b"\xff\xfe\xfd\x00not-utf8")
        provider = IdentityTokenFile(f)
        with pytest.raises(IdentityTokenFileError) as exc_info:
            provider()
        assert exc_info.value.path == f

    def test_identity_token_file_empty_raises_anthropic_error(self, tmp_path: pathlib.Path) -> None:
        f = tmp_path / "token"
        f.write_text("")
        provider = IdentityTokenFile(f)
        with pytest.raises(IdentityTokenFileError, match="empty") as exc_info:
            provider()
        assert exc_info.value.path == f

    def test_user_oauth_malformed_expires_at_raises_anthropic_error(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        """An ISO8601 string in `expires_at` must raise AnthropicError naming the expected shape."""
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        _write_profile(
            tmp_path,
            "default",
            {"authentication": {"type": "user_oauth"}},
            {"access_token": "tok", "expires_at": "2030-01-01T00:00:00Z"},
        )
        with pytest.raises(AnthropicError, match="expires_at"):
            CredentialsFile("default")()


class TestTokenCacheDeadlock:
    def test_non_anthropic_error_from_provider_releases_waiters(self) -> None:
        """A non-`AnthropicError` / non-`httpx2.HTTPError` from the leader
        provider must still release `_refresh_event` so concurrent waiters
        don't deadlock."""
        import threading as _threading

        ready = _threading.Event()
        release_leader = _threading.Event()

        class FlakyProvider:
            calls = 0

            def __call__(self, *, force_refresh: bool = False) -> AccessToken:  # noqa: ARG002
                self.calls += 1
                if self.calls == 1:
                    ready.set()
                    release_leader.wait(timeout=2)
                    raise RuntimeError("programmer error from a custom provider")
                return AccessToken("fresh", expires_at=None)

        provider = FlakyProvider()
        cache = TokenCache(provider)

        leader_error: List[BaseException] = []

        def run_leader() -> None:
            try:
                cache.get_token()
            except BaseException as err:
                leader_error.append(err)

        leader = _threading.Thread(target=run_leader, daemon=True)
        leader.start()
        assert ready.wait(timeout=2)

        waiter_error: List[BaseException] = []
        waiter_result: List[str] = []

        def run_waiter() -> None:
            try:
                waiter_result.append(cache.get_token())
            except BaseException as err:
                waiter_error.append(err)

        waiter = _threading.Thread(target=run_waiter, daemon=True)
        waiter.start()

        release_leader.set()
        leader.join(timeout=5)
        assert not leader.is_alive(), "leader deadlocked after provider raised"
        waiter.join(timeout=5)
        assert not waiter.is_alive(), "waiter deadlocked after leader failed"

        assert len(leader_error) == 1
        assert isinstance(leader_error[0], RuntimeError)

        assert cache.get_token() == "fresh"

    def test_value_error_from_provider_propagates_cleanly(self) -> None:
        """A `ValueError` (e.g. from a provider that parses a JWT) escapes
        but the cache state is clean — the next call succeeds without hanging."""

        class P:
            calls = 0

            def __call__(self, *, force_refresh: bool = False) -> AccessToken:  # noqa: ARG002
                self.calls += 1
                if self.calls == 1:
                    raise ValueError("malformed assertion")
                return AccessToken("ok", expires_at=None)

        cache = TokenCache(P())
        with pytest.raises(ValueError, match="malformed assertion"):
            cache.get_token()
        assert cache.get_token() == "ok"


class _SubclassedAnthropic(Anthropic):
    pass


class _SubclassedAsyncAnthropic(AsyncAnthropic):
    pass


@pytest.mark.usefixtures("clean_env", "no_default_creds_file")
class TestCredentialPrecedence:
    """Credential precedence per the WIF user guide and the credential-
    resolution spec: explicit ctor args (step 1) beat env vars (step 2),
    which beat profile / federation auto-discovery (steps 3-5).

    A static env credential (step 2) shadows auto-discovery (steps 3-5),
    silently disabling profile / federation — we warn about that. It does
    NOT shadow an explicit `credentials=` argument (step 1): an explicit
    credentials provider wins over env `ANTHROPIC_API_KEY` /
    `ANTHROPIC_AUTH_TOKEN` outright.

    Passing two explicit credential arguments to one constructor or
    `copy()` call raises.
    """

    @pytest.fixture(autouse=True)
    def _reset_shadow_one_shot(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr("anthropic.lib.credentials._auth._warn_once_seen", set[str]())

    @staticmethod
    def _walk_sync_auth(client: Anthropic) -> httpx2.Request:
        request = client._build_request(FinalRequestOptions(method="get", url="/foo"))
        auth = client.custom_auth
        flow = auth.sync_auth_flow(request) if auth is not None else None
        if flow is None:
            return request
        modified = next(flow)
        try:
            flow.send(httpx2.Response(200))
        except StopIteration:
            pass
        return modified

    @pytest.fixture
    def credential_arguments(self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path) -> dict[str, Any]:
        """A value for each credential argument. The one named `x` sends `Bearer from-x`."""
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        _write_profile(tmp_path, "dev", {"type": "external"}, {"access_token": "from-profile"})
        _write_profile(tmp_path, "in-memory", {"type": "external"}, {"access_token": "from-config"})
        return {
            "api_key": "from-api_key",
            "auth_token": "from-auth_token",
            "credentials": StaticToken("from-credentials"),
            "config": {
                "authentication": {
                    "type": "user_oauth",
                    "credentials_path": str(tmp_path / "credentials" / "in-memory.json"),
                }
            },
            "profile": "dev",
        }

    @staticmethod
    async def _sent_authorization(client: Anthropic | AsyncAnthropic, respx_mock: MockRouter) -> list[str]:
        _mock_messages_endpoint(respx_mock)
        if isinstance(client, Anthropic):
            _send_message(client)
        else:
            await _send_message_async(client)
        request = cast("list[MockRequestCall]", respx_mock.calls)[-1].request
        assert "X-Api-Key" not in request.headers
        return request.headers.get_list("Authorization")

    # -- step 1 beats step 2: explicit credentials= beats env static --------

    def test_explicit_credentials_beats_env_api_key(
        self, clean_env: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Per spec, explicit `credentials=` is step 1 and beats env
        `ANTHROPIC_API_KEY` (step 2). The credentials provider wins, env
        api_key is ignored entirely, not on the wire, no warning."""
        clean_env.setenv("ANTHROPIC_API_KEY", "sk-from-env")
        with caplog.at_level(logging.WARNING, logger="anthropic.lib.credentials._auth"):
            client = Anthropic(credentials=StaticToken("bearer-from-creds"))
        assert client.api_key is None
        assert client.auth_token is None
        assert client.credentials is not None
        req = self._walk_sync_auth(client)
        assert req.headers.get("X-Api-Key") is None
        assert req.headers.get("Authorization") == "Bearer bearer-from-creds"
        assert not any("takes precedence" in r.message for r in caplog.records)

    def test_explicit_credentials_beats_env_auth_token(
        self, clean_env: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
    ) -> None:
        clean_env.setenv("ANTHROPIC_AUTH_TOKEN", "env-auth-token")
        with caplog.at_level(logging.WARNING, logger="anthropic.lib.credentials._auth"):
            client = Anthropic(credentials=StaticToken("bearer-from-creds"))
        assert client.auth_token is None
        assert client.credentials is not None
        req = self._walk_sync_auth(client)
        assert req.headers.get("Authorization") == "Bearer bearer-from-creds"
        assert not any("takes precedence" in r.message for r in caplog.records)

    def test_explicit_config_beats_env_api_key(
        self, clean_env: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, tmp_path: pathlib.Path
    ) -> None:
        """Explicit `config=` is also step 1 and beats env api_key."""
        jwt = tmp_path / "jwt"
        jwt.write_text("ext-jwt.ext-jwt.ext-jwt")
        clean_env.setenv("ANTHROPIC_API_KEY", "sk-from-env")
        with caplog.at_level(logging.WARNING, logger="anthropic.lib.credentials._auth"):
            client = Anthropic(
                config={
                    "organization_id": "org_x",
                    "authentication": {
                        "type": "oidc_federation",
                        "federation_rule_id": "fdrl_x",
                        "identity_token": {"source": "file", "path": str(jwt)},
                    },
                }
            )
        assert client.api_key is None
        assert isinstance(client.credentials, InMemoryConfig)

    @pytest.mark.respx()
    @pytest.mark.parametrize("client_cls", [Anthropic, AsyncAnthropic])
    @pytest.mark.parametrize("name", _CREDENTIAL_ARGUMENTS)
    async def test_passed_credential_ignores_the_environment(
        self,
        respx_mock: MockRouter,
        clean_env: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
        credential_arguments: dict[str, Any],
        client_cls: type[Anthropic] | type[AsyncAnthropic],
        name: str,
    ) -> None:
        clean_env.setenv("ANTHROPIC_API_KEY", "env-key")
        clean_env.setenv("ANTHROPIC_AUTH_TOKEN", "env-token")
        clean_env.setenv("ANTHROPIC_PROFILE", "missing-profile")
        client = client_cls(**{name: credential_arguments[name]})
        assert await self._sent_authorization(client, respx_mock) == [f"Bearer from-{name}"]
        assert [r.getMessage() for r in caplog.records if r.levelno >= logging.WARNING] == []

    # -- step 1 ∩ step 1: two explicit credential arguments ------------------

    @pytest.mark.parametrize("client_cls", [Anthropic, AsyncAnthropic])
    @pytest.mark.parametrize("names", list(itertools.combinations(_CREDENTIAL_ARGUMENTS, 2)), ids="+".join)
    def test_two_passed_credentials_raise(
        self,
        credential_arguments: dict[str, Any],
        client_cls: type[Anthropic] | type[AsyncAnthropic],
        names: tuple[str, str],
    ) -> None:
        passed = {name: credential_arguments[name] for name in names}
        message = (
            "Pass at most one of `api_key=`, `auth_token=`, `credentials=`, `config=`, or `profile=`. "
            f"Received `{names[0]}=`, `{names[1]}=`."
        )

        with pytest.raises(ValueError) as constructed:
            client_cls(**passed)
        assert str(constructed.value) == message

        with pytest.raises(ValueError) as copied:
            client_cls(api_key="parent-key").copy(**passed)
        assert str(copied.value) == message

    # -- step 2 shadows steps 3-5: env static shadows auto-discovery ---------

    def test_env_api_key_shadows_env_federation_trio_with_warning(
        self, clean_env: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, tmp_path: pathlib.Path
    ) -> None:
        """Env `ANTHROPIC_API_KEY` + env federation trio → api_key wins
        (step 2 beats step 4), warn so the user knows WIF is being shadowed."""
        jwt = tmp_path / "jwt"
        jwt.write_text("ext-jwt.ext-jwt.ext-jwt")
        clean_env.setenv("ANTHROPIC_API_KEY", "sk-from-env")
        clean_env.setenv("ANTHROPIC_IDENTITY_TOKEN_FILE", str(jwt))
        clean_env.setenv("ANTHROPIC_FEDERATION_RULE_ID", "fdrl_01abc")
        clean_env.setenv("ANTHROPIC_ORGANIZATION_ID", "00000000-0000-0000-0000-000000000000")
        with caplog.at_level(logging.WARNING, logger="anthropic.lib.credentials._auth"):
            client = Anthropic()
        assert client.api_key == "sk-from-env"
        assert client.credentials is None
        assert any("ANTHROPIC_API_KEY" in r.message and "profile / federation" in r.message for r in caplog.records)

    def test_env_api_key_shadows_env_profile_with_warning(
        self, clean_env: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
    ) -> None:
        clean_env.setenv("ANTHROPIC_API_KEY", "sk-from-env")
        clean_env.setenv("ANTHROPIC_PROFILE", "dev")
        with caplog.at_level(logging.WARNING, logger="anthropic.lib.credentials._auth"):
            client = Anthropic()
        assert client.api_key == "sk-from-env"
        assert client.credentials is None
        assert any("ANTHROPIC_API_KEY" in r.message and "profile / federation" in r.message for r in caplog.records)

    def test_env_api_key_alone_does_not_warn(
        self, clean_env: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
    ) -> None:
        """No shadow if there's nothing to shadow — env api_key alone (no
        auto-discoverable credential signals) is just the normal path."""
        clean_env.setenv("ANTHROPIC_API_KEY", "sk-from-env")
        with caplog.at_level(logging.WARNING, logger="anthropic.lib.credentials._auth"):
            client = Anthropic()
        assert client.api_key == "sk-from-env"
        assert not any("takes precedence" in r.message for r in caplog.records)

    # -- step 2: both static env vars are set -------------------------------

    @pytest.mark.respx()
    @pytest.mark.parametrize("client_cls", [Anthropic, AsyncAnthropic])
    async def test_env_api_key_and_auth_token_warn_once_per_process(
        self,
        respx_mock: MockRouter,
        clean_env: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
        client_cls: type[Anthropic] | type[AsyncAnthropic],
    ) -> None:
        clean_env.setenv("ANTHROPIC_API_KEY", "env-key")
        clean_env.setenv("ANTHROPIC_AUTH_TOKEN", "env-token")

        client = client_cls()

        assert [(r.name, r.levelno) for r in caplog.records if r.getMessage() == _BOTH_STATIC_ENV_VARS_WARNING] == [
            ("anthropic.lib.credentials._auth", logging.WARNING)
        ]
        assert await self._sent_authorization(client, respx_mock) == ["Bearer env-key"]

        Anthropic()
        AsyncAnthropic()

        assert caplog.messages.count(_BOTH_STATIC_ENV_VARS_WARNING) == 1

    @pytest.mark.parametrize("client_cls", [Anthropic, AsyncAnthropic])
    @pytest.mark.parametrize(
        "env",
        [
            pytest.param({"ANTHROPIC_API_KEY": "env-key"}, id="only the key"),
            pytest.param({"ANTHROPIC_AUTH_TOKEN": "env-token"}, id="only the token"),
            pytest.param({"ANTHROPIC_API_KEY": "env-key", "ANTHROPIC_AUTH_TOKEN": ""}, id="empty token"),
            pytest.param({"ANTHROPIC_API_KEY": "", "ANTHROPIC_AUTH_TOKEN": "env-token"}, id="empty key"),
        ],
    )
    def test_one_static_env_var_does_not_warn(
        self,
        clean_env: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
        client_cls: type[Anthropic] | type[AsyncAnthropic],
        env: dict[str, str],
    ) -> None:
        for key, value in env.items():
            clean_env.setenv(key, value)

        client_cls()

        assert [r.getMessage() for r in caplog.records if r.levelno >= logging.WARNING] == []

    # -- steps 2-5: the first environment source that is set is the only one used --

    @pytest.mark.respx(assert_all_called=False)
    @pytest.mark.parametrize("client_cls", [Anthropic, AsyncAnthropic])
    @pytest.mark.parametrize(
        "first", range(5), ids=["api key", "auth token", "profile", "federation", "active profile"]
    )
    async def test_environment_order(
        self,
        respx_mock: MockRouter,
        clean_env: pytest.MonkeyPatch,
        tmp_path: pathlib.Path,
        client_cls: type[Anthropic] | type[AsyncAnthropic],
        first: int,
    ) -> None:
        """With the sources before `first` unset and every later one set, `first` is sent."""
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        _write_profile(tmp_path, "dev", {"type": "external"}, {"access_token": "from-profile"})
        _write_profile(tmp_path, "default", {"type": "external"}, {"access_token": "from-active-profile"})
        _mock_token_exchange(respx_mock, BASE_URL, "from-federation")
        sources: list[tuple[dict[str, str], str]] = [
            ({"ANTHROPIC_API_KEY": "from-api-key"}, "from-api-key"),
            ({"ANTHROPIC_AUTH_TOKEN": "from-auth-token"}, "from-auth-token"),
            ({"ANTHROPIC_PROFILE": "dev"}, "from-profile"),
            (
                {
                    "ANTHROPIC_IDENTITY_TOKEN": "ext-jwt",
                    "ANTHROPIC_FEDERATION_RULE_ID": "fdrl_01abc",
                    "ANTHROPIC_ORGANIZATION_ID": "org-uuid",
                },
                "from-federation",
            ),
            ({}, "from-active-profile"),
        ]
        for env, _ in sources[first:]:
            for key, value in env.items():
                clean_env.setenv(key, value)

        client = client_cls()

        assert await self._sent_authorization(client, respx_mock) == [f"Bearer {sources[first][1]}"]
        held = [client.api_key, client.auth_token, client.credentials]
        assert len([credential for credential in held if credential is not None]) == 1

    # -- copy(): a passed credential replaces the parent's, none inherits it --

    @pytest.mark.respx()
    @pytest.mark.parametrize("client_cls", [Anthropic, AsyncAnthropic])
    @pytest.mark.parametrize(("parent", "passed"), list(itertools.permutations(_CREDENTIAL_ARGUMENTS, 2)))
    async def test_copy_credential_replaces_the_parents(
        self,
        respx_mock: MockRouter,
        credential_arguments: dict[str, Any],
        client_cls: type[Anthropic] | type[AsyncAnthropic],
        parent: str,
        passed: str,
    ) -> None:
        client = client_cls(**{parent: credential_arguments[parent]})
        copied = client.copy(**{passed: credential_arguments[passed]})
        assert await self._sent_authorization(copied, respx_mock) == [f"Bearer from-{passed}"]

    @pytest.mark.respx()
    @pytest.mark.parametrize("client_cls", [Anthropic, AsyncAnthropic])
    @pytest.mark.parametrize("parent", _CREDENTIAL_ARGUMENTS)
    async def test_copy_inherits_the_parents_credential(
        self,
        respx_mock: MockRouter,
        credential_arguments: dict[str, Any],
        client_cls: type[Anthropic] | type[AsyncAnthropic],
        parent: str,
    ) -> None:
        copied = client_cls(**{parent: credential_arguments[parent]}).copy()
        assert await self._sent_authorization(copied, respx_mock) == [f"Bearer from-{parent}"]

    @pytest.mark.respx()
    @pytest.mark.parametrize("client_cls", [Anthropic, AsyncAnthropic])
    async def test_copy_of_a_client_resolved_from_both_env_vars(
        self,
        respx_mock: MockRouter,
        clean_env: pytest.MonkeyPatch,
        client_cls: type[Anthropic] | type[AsyncAnthropic],
    ) -> None:
        clean_env.setenv("ANTHROPIC_API_KEY", "env-key")
        clean_env.setenv("ANTHROPIC_AUTH_TOKEN", "env-token")
        copied = client_cls().copy()
        assert await self._sent_authorization(copied, respx_mock) == ["Bearer env-key"]

    @pytest.mark.respx()
    @pytest.mark.parametrize("client_cls", [Anthropic, AsyncAnthropic])
    @pytest.mark.parametrize("parent", ["auth_token", "credentials"])
    async def test_copy_of_a_client_assigned_a_second_credential(
        self,
        respx_mock: MockRouter,
        credential_arguments: dict[str, Any],
        client_cls: type[Anthropic] | type[AsyncAnthropic],
        parent: str,
    ) -> None:
        client = client_cls(**{parent: credential_arguments[parent]})
        client.api_key = "assigned-key"
        assert await self._sent_authorization(client, respx_mock) == ["Bearer assigned-key"]
        assert await self._sent_authorization(client.copy(), respx_mock) == ["Bearer assigned-key"]

    @pytest.mark.respx()
    @pytest.mark.parametrize("client_cls", [_SubclassedAnthropic, _SubclassedAsyncAnthropic])
    async def test_copy_credentials_replaces_a_subclass_api_key(
        self,
        respx_mock: MockRouter,
        credential_arguments: dict[str, Any],
        client_cls: type[Anthropic] | type[AsyncAnthropic],
    ) -> None:
        copied = client_cls(api_key="parent-key").copy(credentials=credential_arguments["credentials"])
        assert await self._sent_authorization(copied, respx_mock) == ["Bearer from-credentials"]

    # -- copy(): the host and headers a credential brings go where it goes ---

    @pytest.fixture(params=["config", "profile", "environment"])
    def parent_arguments(
        self, request: pytest.FixtureRequest, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> dict[str, Any]:
        """Constructor arguments for a credential that brings the host `parent.example` and the
        workspace ID `wrkspc_parent`. The profile `other` brings `other.example` and `wrkspc_other`."""
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        for name in ("parent", "other"):
            _write_profile(
                tmp_path,
                name,
                {"type": "external", "base_url": f"https://{name}.example", "workspace_id": f"wrkspc_{name}"},
                {"access_token": f"from-{name}"},
            )
        if request.param == "config":
            return {
                "config": {
                    "base_url": "https://parent.example",
                    "workspace_id": "wrkspc_parent",
                    "authentication": {
                        "type": "user_oauth",
                        "credentials_path": str(tmp_path / "credentials" / "parent.json"),
                    },
                }
            }
        if request.param == "profile":
            return {"profile": "parent"}
        clean_env.setenv("ANTHROPIC_PROFILE", "parent")
        return {}

    @staticmethod
    async def _sent_host_and_workspace(
        client: Anthropic | AsyncAnthropic, respx_mock: MockRouter
    ) -> tuple[str, str | None]:
        respx_mock.post(url__regex=r"^https://[^/]+/v1/messages$").mock(return_value=_message_response())
        if isinstance(client, Anthropic):
            _send_message(client)
        else:
            await _send_message_async(client)
        request = cast("list[MockRequestCall]", respx_mock.calls)[-1].request
        return request.url.host, request.headers.get("anthropic-workspace-id")

    @pytest.mark.respx()
    @pytest.mark.parametrize("client_cls", [Anthropic, AsyncAnthropic])
    async def test_copy_credential_drops_the_parents_host_and_headers(
        self,
        respx_mock: MockRouter,
        parent_arguments: dict[str, Any],
        client_cls: type[Anthropic] | type[AsyncAnthropic],
    ) -> None:
        client = client_cls(**parent_arguments)
        for copied in (client.copy(api_key="new-key"), client.copy().copy(api_key="new-key")):
            assert await self._sent_host_and_workspace(copied, respx_mock) == ("api.anthropic.com", None)

    @pytest.mark.respx()
    @pytest.mark.parametrize("client_cls", [Anthropic, AsyncAnthropic])
    async def test_copy_credential_brings_its_own_host_and_headers(
        self,
        respx_mock: MockRouter,
        parent_arguments: dict[str, Any],
        client_cls: type[Anthropic] | type[AsyncAnthropic],
    ) -> None:
        for client in (client_cls(**parent_arguments), client_cls(api_key="parent-key")):
            copied = client.copy(profile="other")
            assert await self._sent_host_and_workspace(copied, respx_mock) == ("other.example", "wrkspc_other")

    @pytest.mark.respx()
    @pytest.mark.parametrize("client_cls", [Anthropic, AsyncAnthropic])
    async def test_copy_inherits_the_parents_host_and_headers(
        self,
        respx_mock: MockRouter,
        parent_arguments: dict[str, Any],
        client_cls: type[Anthropic] | type[AsyncAnthropic],
    ) -> None:
        client = client_cls(**parent_arguments)
        for inheritor in (client, client.copy(), client.copy(set_default_headers={})):
            assert await self._sent_host_and_workspace(inheritor, respx_mock) == ("parent.example", "wrkspc_parent")

        client.api_key = "assigned-key"
        for inheritor in (client, client.copy()):
            assert await self._sent_host_and_workspace(inheritor, respx_mock) == ("parent.example", "wrkspc_parent")

    @pytest.mark.respx()
    @pytest.mark.parametrize("client_cls", [Anthropic, AsyncAnthropic])
    @pytest.mark.parametrize("passed_to", ["constructor", "environment", "attribute", "copy"])
    async def test_copy_credential_keeps_a_passed_base_url(
        self,
        respx_mock: MockRouter,
        clean_env: pytest.MonkeyPatch,
        parent_arguments: dict[str, Any],
        client_cls: type[Anthropic] | type[AsyncAnthropic],
        passed_to: str,
    ) -> None:
        if passed_to == "environment":
            clean_env.setenv("ANTHROPIC_BASE_URL", "https://passed.example")
        client = client_cls(
            **parent_arguments, base_url="https://passed.example" if passed_to == "constructor" else None
        )
        if passed_to == "attribute":
            client.base_url = "https://passed.example"
        copied = client.copy(api_key="new-key", base_url="https://passed.example" if passed_to == "copy" else None)
        assert await self._sent_host_and_workspace(copied, respx_mock) == ("passed.example", None)

    @pytest.mark.respx()
    @pytest.mark.parametrize("client_cls", [Anthropic, AsyncAnthropic])
    async def test_copy_credential_keeps_passed_default_headers(
        self,
        respx_mock: MockRouter,
        parent_arguments: dict[str, Any],
        client_cls: type[Anthropic] | type[AsyncAnthropic],
    ) -> None:
        client = client_cls(**parent_arguments, default_headers={"anthropic-workspace-id": "wrkspc_passed"})
        assert await self._sent_host_and_workspace(client, respx_mock) == ("parent.example", "wrkspc_passed")
        copied = client.copy(api_key="new-key")
        assert await self._sent_host_and_workspace(copied, respx_mock) == ("api.anthropic.com", "wrkspc_passed")

    # -- step 2: empty env values are unset, not empty credentials -----------

    @pytest.mark.parametrize("client_cls", [Anthropic, AsyncAnthropic])
    def test_empty_env_auth_token_is_unset(
        self, clean_env: pytest.MonkeyPatch, client_cls: type[Anthropic] | type[AsyncAnthropic]
    ) -> None:
        """`ANTHROPIC_AUTH_TOKEN=` (present but empty) must not produce a
        malformed `Authorization: Bearer ` header."""
        clean_env.setenv("ANTHROPIC_API_KEY", "sk-from-env")
        clean_env.setenv("ANTHROPIC_AUTH_TOKEN", "")
        client = client_cls()
        request = client._build_request(FinalRequestOptions(method="get", url="/foo"))
        assert request.headers.get("Authorization") == "Bearer sk-from-env"
        assert request.headers.get("X-Api-Key") is None
        assert client.auth_token is None

    @pytest.mark.parametrize("client_cls", [Anthropic, AsyncAnthropic])
    def test_empty_env_credentials_fall_through_to_no_auth(
        self, clean_env: pytest.MonkeyPatch, client_cls: type[Anthropic] | type[AsyncAnthropic]
    ) -> None:
        """Both env vars empty → same "no auth configured" error as unset,
        rather than sending an empty `Authorization: Bearer `."""
        clean_env.setenv("ANTHROPIC_API_KEY", "")
        clean_env.setenv("ANTHROPIC_AUTH_TOKEN", "")
        client = client_cls()
        with pytest.raises(TypeError, match="Could not resolve authentication method"):
            client._build_request(FinalRequestOptions(method="get", url="/foo"))
        assert client.api_key is None
        assert client.auth_token is None

    # -- step 1 alone: credentials= works normally --------------------------

    def test_credentials_only_still_works(self, caplog: pytest.LogCaptureFixture) -> None:
        with caplog.at_level(logging.WARNING, logger="anthropic.lib.credentials._auth"):
            client = Anthropic(credentials=StaticToken("bearer-from-creds"))
        req = self._walk_sync_auth(client)
        assert req.headers.get("X-Api-Key") is None
        assert req.headers.get("Authorization") == "Bearer bearer-from-creds"
        assert not any("takes precedence" in r.message for r in caplog.records)

    # -- one-shot warning ---------------------------------------------------

    def test_shadow_warning_is_one_shot_per_process(
        self, clean_env: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
    ) -> None:
        """The shadow warning is emitted once per shadow-key per process so
        repeated client construction doesn't spam logs."""
        clean_env.setenv("ANTHROPIC_API_KEY", "sk-from-env")
        clean_env.setenv("ANTHROPIC_PROFILE", "dev")
        with caplog.at_level(logging.WARNING, logger="anthropic.lib.credentials._auth"):
            Anthropic()
            Anthropic()
            Anthropic()
        shadow_records = [r for r in caplog.records if "takes precedence" in r.message]
        assert len(shadow_records) == 1


@pytest.mark.usefixtures("clean_env", "no_default_creds_file")
class TestDanglingActiveConfig:
    """`active_config` pointer file naming a profile with no matching
    `configs/<profile>.json` should surface a clear error rather than
    silently falling through to "no auth configured".
    """

    def test_pointer_at_missing_profile_raises(self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path) -> None:
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        (tmp_path / "active_config").write_text("prod")
        with pytest.raises(AnthropicError, match="prod"):
            default_credentials()

    def test_pointer_at_missing_profile_raises_via_client(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        (tmp_path / "active_config").write_text("prod")
        with pytest.raises(AnthropicError, match="prod"):
            Anthropic()

    def test_empty_pointer_file_is_silent_fallthrough(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        (tmp_path / "active_config").write_text("")
        assert default_credentials() is None

    def test_pointer_at_present_profile_loads_normally(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        (tmp_path / "active_config").write_text("prod")
        _write_profile(tmp_path, "prod", {"type": "external"}, {"access_token": "from-prod"})
        result = default_credentials()
        assert result is not None
        assert isinstance(result.provider, CredentialsFile)
        assert result.provider().token == "from-prod"


# --------------------------------------------------------------------------- #
# Secret hygiene: masked reprs and traceback frame locals
# --------------------------------------------------------------------------- #

_SECRET_ASSERTION = "eyJ-SECRET-ASSERTION-MATERIAL-eyJ"
_SECRET_MINTED = "sk-ant-oat01-MINTED-SECRET"


class TestAccessTokenReprMasking:
    def test_long_token_masked_to_last_four(self) -> None:
        tok = AccessToken(token="sk-ant-oat01-SECRETMATERIAL", expires_at=123)
        assert repr(tok) == "AccessToken(token='...RIAL', expires_at=123)"
        assert str(tok) == repr(tok)

    def test_short_token_fully_masked(self) -> None:
        assert repr(AccessToken(token="hunter2")) == "AccessToken(token='**********', expires_at=None)"

    def test_non_str_token_does_not_crash_repr(self) -> None:
        # A malformed token endpoint can produce a non-str token; repr must
        # not raise (crash reporters call it blindly).
        assert repr(AccessToken(token=cast(Any, 12345))) == "AccessToken(token='**********', expires_at=None)"


class TestEmptySecretFieldFalsiness:
    """The missing-token guards test truthiness of SecretStr-wrapped values,
    which rides on `SecretStr.__len__` (present across the supported
    pydantic range) — pin empty-string behavior through the public path so a
    pydantic regression can't silently turn the guards into passes."""

    def test_empty_access_token_treated_as_missing(self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path) -> None:
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        _write_profile(
            tmp_path,
            "default",
            config={"type": "authorized_user", "client_id": "cid"},
            credentials={"access_token": "", "refresh_token": "rt"},
        )
        with pytest.raises(AnthropicError, match="missing 'access_token'"):
            CredentialsFile()()

    def test_empty_refresh_token_treated_as_missing(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        _write_profile(
            tmp_path,
            "default",
            config={"type": "authorized_user", "client_id": "cid"},
            credentials={"access_token": "at", "refresh_token": ""},
        )
        with pytest.raises(WorkloadIdentityError, match="must include 'refresh_token'"):
            CredentialsFile()()


def _sdk_frame_locals(exc: BaseException) -> List["tuple[str, Dict[str, Any]]"]:
    """(code name, locals) for every traceback frame owned by the anthropic
    package, across the full `__context__` / `__cause__` chain."""
    pkg_root = str(pathlib.Path(anthropic.__file__).parent)
    out: List["tuple[str, Dict[str, Any]]"] = []
    seen: "set[int]" = set()

    def walk(e: Optional[BaseException]) -> None:
        if e is None or id(e) in seen:
            return
        seen.add(id(e))
        tb = e.__traceback__
        while tb is not None:
            code = tb.tb_frame.f_code
            if code.co_filename.startswith(pkg_root):
                out.append((code.co_name, dict(tb.tb_frame.f_locals)))
            tb = tb.tb_next
        walk(e.__context__)
        walk(e.__cause__)

    walk(exc)
    return out


def _assert_not_in_sdk_frame_locals(exc: BaseException, *secrets: str) -> None:
    frames = _sdk_frame_locals(exc)
    assert frames, "expected at least one SDK-owned frame in the traceback"
    for name, frame_locals in frames:
        for var, value in frame_locals.items():
            for secret in secrets:
                assert secret not in repr(value), f"secret retained in frame {name!r} local {var!r}"


class TestNoSecretsInTracebackFrameLocals:
    """Exceptions from the token-exchange paths must not retain credential
    material in traceback frame locals (across the `__traceback__` /
    `__context__` / `__cause__` chain). Plain `logging.exception` never
    prints locals, but crash reporters that capture them — stdlib
    `TracebackException(..., capture_locals=True)`, rich tracebacks,
    Sentry's default local-variable capture — render each local's `repr`,
    which is why SecretStr-wrapped locals are safe to retain."""

    def _workload_provider(self, handler: Callable[[httpx2.Request], httpx2.Response]) -> WorkloadIdentityCredentials:
        creds = WorkloadIdentityCredentials(
            identity_token_provider=lambda: _SECRET_ASSERTION,
            federation_rule_id="fdrl_01abc",
            organization_id="org-uuid",
            http_client=httpx2.Client(transport=httpx2.MockTransport(handler)),
        )
        creds.bind_base_url(BASE_URL)
        return creds

    def test_http_4xx_does_not_retain_assertion(self) -> None:
        provider = self._workload_provider(lambda _: httpx2.Response(401, json={"error": "invalid_grant"}))
        with pytest.raises(WorkloadIdentityError) as exc_info:
            provider()
        _assert_not_in_sdk_frame_locals(exc_info.value, _SECRET_ASSERTION)

    @pytest.mark.parametrize("expires_in", ['"NaN"', "1e400"], ids=["nan-string", "float-overflow"])
    def test_invalid_expires_in_does_not_retain_minted_token(self, expires_in: str) -> None:
        provider = self._workload_provider(
            lambda _: httpx2.Response(
                200, content=f'{{"access_token": "{_SECRET_MINTED}", "expires_in": {expires_in}}}'
            )
        )
        with pytest.raises(WorkloadIdentityError) as exc_info:
            provider()
        _assert_not_in_sdk_frame_locals(exc_info.value, _SECRET_ASSERTION, _SECRET_MINTED)

    def test_token_type_mismatch_does_not_retain_minted_token(self) -> None:
        provider = self._workload_provider(
            lambda _: httpx2.Response(
                200, json={"access_token": _SECRET_MINTED, "expires_in": 600, "token_type": "MAC"}
            )
        )
        with pytest.raises(WorkloadIdentityError) as exc_info:
            provider()
        _assert_not_in_sdk_frame_locals(exc_info.value, _SECRET_ASSERTION, _SECRET_MINTED)

    def test_non_json_response_does_not_retain_assertion(self) -> None:
        provider = self._workload_provider(lambda _: httpx2.Response(200, text="<html>gateway error</html>"))
        with pytest.raises(WorkloadIdentityError) as exc_info:
            provider()
        _assert_not_in_sdk_frame_locals(exc_info.value, _SECRET_ASSERTION)
        # The json decoder frames hold the raw response text (which token
        # endpoints can echo the assertion into); the raise site must have
        # dropped the chained cause's traceback entirely.
        cause = exc_info.value.__cause__
        assert cause is not None and cause.__traceback__ is None

    def test_json_string_echo_response_does_not_retain_assertion(self) -> None:
        """A 200 whose body is a JSON *string* echoing the assertion must be
        rejected at the wrap boundary — never bound to a frame local on its
        way to the type error."""
        provider = self._workload_provider(lambda _: httpx2.Response(200, json=_SECRET_ASSERTION))
        with pytest.raises(WorkloadIdentityError, match="expected an object") as exc_info:
            provider()
        _assert_not_in_sdk_frame_locals(exc_info.value, _SECRET_ASSERTION)

    def test_transport_error_does_not_retain_assertion(self) -> None:
        def raise_connect_error(req: httpx2.Request) -> httpx2.Response:
            raise httpx2.ConnectError("connection refused", request=req)

        provider = self._workload_provider(raise_connect_error)
        with pytest.raises(WorkloadIdentityError) as exc_info:
            provider()
        _assert_not_in_sdk_frame_locals(exc_info.value, _SECRET_ASSERTION)
        # The chained httpx error's frames hold the serialized request body;
        # the raise site must have dropped its traceback entirely.
        cause = exc_info.value.__cause__
        assert cause is not None and cause.__traceback__ is None

    def test_oversized_assertion_not_retained(self) -> None:
        big = "A" * (17 * 1024)
        provider = WorkloadIdentityCredentials(
            identity_token_provider=lambda: big,
            federation_rule_id="fdrl_01abc",
            organization_id="org-uuid",
            http_client=httpx2.Client(),
        )
        with pytest.raises(WorkloadIdentityError) as exc_info:
            provider()
        _assert_not_in_sdk_frame_locals(exc_info.value, big)

    def _write_refresh_profile(self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path) -> None:
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        _write_profile(
            tmp_path,
            "default",
            config={"type": "authorized_user", "client_id": "cid"},
            credentials={
                "access_token": "old-access-SECRET",
                "expires_at": int(time.time()) - 1,
                "refresh_token": "rt-SECRET",
            },
        )

    @pytest.mark.respx(base_url=BASE_URL)
    def test_refresh_failure_does_not_retain_refresh_token(
        self, respx_mock: MockRouter, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        self._write_refresh_profile(clean_env, tmp_path)
        respx_mock.post(TOKEN_ENDPOINT).mock(return_value=httpx2.Response(400, json={"error": "invalid_grant"}))
        with pytest.raises(WorkloadIdentityError) as exc_info:
            CredentialsFile()()
        _assert_not_in_sdk_frame_locals(exc_info.value, "rt-SECRET", "old-access-SECRET")

    @pytest.mark.respx(base_url=BASE_URL)
    @pytest.mark.parametrize("expires_in", ['"NaN"', "1e400"], ids=["nan-string", "float-overflow"])
    def test_refresh_invalid_expires_does_not_retain_new_token(
        self, respx_mock: MockRouter, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path, expires_in: str
    ) -> None:
        self._write_refresh_profile(clean_env, tmp_path)
        respx_mock.post(TOKEN_ENDPOINT).mock(
            return_value=httpx2.Response(
                200, content=f'{{"access_token": "{_SECRET_MINTED}", "expires_in": {expires_in}}}'
            )
        )
        with pytest.raises(WorkloadIdentityError) as exc_info:
            CredentialsFile()()
        _assert_not_in_sdk_frame_locals(exc_info.value, "rt-SECRET", "old-access-SECRET", _SECRET_MINTED)

    @pytest.mark.respx(base_url=BASE_URL)
    def test_refresh_non_json_response_raises_redacted_error(
        self, respx_mock: MockRouter, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        """A non-JSON refresh response raises WorkloadIdentityError (it
        previously escaped as a raw json ValueError whose `.doc` carries the
        full response body) and retains no secrets."""
        self._write_refresh_profile(clean_env, tmp_path)
        respx_mock.post(TOKEN_ENDPOINT).mock(return_value=httpx2.Response(200, text="<html>gateway error</html>"))
        with pytest.raises(WorkloadIdentityError, match="non-JSON") as exc_info:
            CredentialsFile()()
        _assert_not_in_sdk_frame_locals(exc_info.value, "rt-SECRET", "old-access-SECRET")
        # As on the jwt-bearer path: the decoder frames hold the raw body.
        cause = exc_info.value.__cause__
        assert cause is not None and cause.__traceback__ is None

    @pytest.mark.respx(base_url=BASE_URL)
    def test_refresh_json_array_response_raises_redacted_error(
        self, respx_mock: MockRouter, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        """A JSON-but-non-object refresh body (which can echo the request's
        refresh token) is rejected at the wrap boundary and never bound to a
        frame local."""
        self._write_refresh_profile(clean_env, tmp_path)
        respx_mock.post(TOKEN_ENDPOINT).mock(return_value=httpx2.Response(200, json=["rt-SECRET"]))
        with pytest.raises(WorkloadIdentityError, match="expected an object") as exc_info:
            CredentialsFile()()
        _assert_not_in_sdk_frame_locals(exc_info.value, "rt-SECRET", "old-access-SECRET")

    def test_scalar_credentials_file_does_not_retain_token(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        """A credentials file whose top level is a JSON string (e.g. a bare
        token pasted into the file) must raise a clean error without the
        value surviving in frame locals."""
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        _write_profile(tmp_path, "default", config={"type": "authorized_user", "client_id": "cid"})
        creds_path = tmp_path / "credentials" / "default.json"
        creds_path.parent.mkdir(parents=True, exist_ok=True)
        creds_path.write_text('"rt-SECRET"')  # JSON scalar, not an object
        creds_path.chmod(0o600)
        with pytest.raises(AnthropicError, match="must contain a JSON object, not str") as exc_info:
            CredentialsFile()()
        _assert_not_in_sdk_frame_locals(exc_info.value, "rt-SECRET")

    @pytest.mark.respx(base_url=BASE_URL)
    def test_refresh_success_writes_raw_tokens_to_disk_and_wire(
        self, respx_mock: MockRouter, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        """SecretStr wrapping is an in-memory concern only: the refresh POST
        body and the persisted credentials file must carry the raw values —
        including unknown string fields, which are wrapped by default and must
        round-trip unchanged."""
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        _write_profile(
            tmp_path,
            "default",
            config={"type": "authorized_user", "client_id": "cid"},
            credentials={
                "access_token": "old-access-SECRET",
                "expires_at": int(time.time()) - 1,
                "refresh_token": "rt-SECRET",
                "id_token": "idt-SECRET",
            },
        )
        respx_mock.post(TOKEN_ENDPOINT).mock(
            return_value=httpx2.Response(
                200, json={"access_token": "new-access", "expires_in": 3600, "refresh_token": "rt-NEW"}
            )
        )
        tok = CredentialsFile()()
        assert tok.token == "new-access"

        sent = json.loads(cast("List[MockRequestCall]", respx_mock.calls)[-1].request.content)
        assert sent == {"grant_type": "refresh_token", "refresh_token": "rt-SECRET", "client_id": "cid"}

        on_disk = json.loads((tmp_path / "credentials" / "default.json").read_text())
        assert on_disk["access_token"] == "new-access"
        assert on_disk["refresh_token"] == "rt-NEW"
        assert on_disk["id_token"] == "idt-SECRET"

    def test_missing_access_token_does_not_retain_refresh_token(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        """A credentials file that has a refresh_token but no access_token
        raises before any exchange; the on-disk dict must not survive raw in
        frame locals."""
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        _write_profile(
            tmp_path,
            "default",
            config={"type": "authorized_user", "client_id": "cid"},
            credentials={"refresh_token": "rt-SECRET"},
        )
        with pytest.raises(AnthropicError, match="missing 'access_token'") as exc_info:
            CredentialsFile()()
        _assert_not_in_sdk_frame_locals(exc_info.value, "rt-SECRET")

    def test_invalid_json_credentials_does_not_retain_raw_text(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        _write_profile(tmp_path, "default", config={"type": "authorized_user", "client_id": "cid"})
        creds_path = tmp_path / "credentials" / "default.json"
        creds_path.parent.mkdir(parents=True, exist_ok=True)
        creds_path.write_text('{"refresh_token": "rt-SECRET", ')  # truncated JSON
        creds_path.chmod(0o600)
        with pytest.raises(AnthropicError, match="not valid JSON") as exc_info:
            CredentialsFile()()
        _assert_not_in_sdk_frame_locals(exc_info.value, "rt-SECRET")
        # The json decoder frames hold the raw file text; the raise site must
        # have dropped the chained cause's traceback entirely.
        cause = exc_info.value.__cause__
        assert cause is not None and cause.__traceback__ is None

    def test_credentials_type_mismatch_does_not_retain_tokens(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        _write_profile(
            tmp_path,
            "default",
            config={"type": "authorized_user", "client_id": "cid"},
            credentials={
                "type": "wrong_type",
                "access_token": "at-SECRET",
                "refresh_token": "rt-SECRET",
            },
        )
        with pytest.raises(AnthropicError, match="has type") as exc_info:
            CredentialsFile()()
        _assert_not_in_sdk_frame_locals(exc_info.value, "at-SECRET", "rt-SECRET")

    def test_corrupt_expires_at_does_not_retain_tokens(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        """`_coerce_expires_at` raises in a secret-free frame, but the error
        propagates through `_call_user_oauth` whose locals hold the creds
        dict — those locals must render redacted. The `id_token` field pins
        the secret-by-default rule: string fields the SDK doesn't know about
        are wrapped too."""
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        _write_profile(
            tmp_path,
            "default",
            config={"type": "authorized_user", "client_id": "cid"},
            credentials={
                "access_token": "at-SECRET",
                "expires_at": "tomorrow",
                "refresh_token": "rt-SECRET",
                "id_token": "idt-SECRET",
            },
        )
        with pytest.raises(AnthropicError, match="invalid 'expires_at'") as exc_info:
            CredentialsFile()()
        _assert_not_in_sdk_frame_locals(exc_info.value, "at-SECRET", "rt-SECRET", "idt-SECRET")

    def test_corrupt_expires_at_external_profile_does_not_retain_token(
        self, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        """Same as above via the no-client_id (externally rotated) path."""
        clean_env.setattr("anthropic.lib.credentials._constants._config_dir", lambda: tmp_path)
        _write_profile(
            tmp_path,
            "default",
            config={"type": "external"},
            credentials={"access_token": "at-SECRET", "expires_at": "tomorrow"},
        )
        with pytest.raises(AnthropicError, match="invalid 'expires_at'") as exc_info:
            CredentialsFile()()
        _assert_not_in_sdk_frame_locals(exc_info.value, "at-SECRET")

    @pytest.mark.respx(base_url=BASE_URL)
    def test_failed_writeback_after_refresh_does_not_retain_tokens(
        self, respx_mock: MockRouter, clean_env: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        """A refresh that succeeds but fails to persist raises the write error
        (the refresh token may have rotated server-side) — but the propagating
        traceback's frames must not retain the new access token, the new or
        old refresh token, or the creds dict."""
        self._write_refresh_profile(clean_env, tmp_path)
        respx_mock.post(TOKEN_ENDPOINT).mock(
            return_value=httpx2.Response(
                200, json={"access_token": _SECRET_MINTED, "expires_in": 3600, "refresh_token": "rt-NEW-SECRET"}
            )
        )

        # Make persistence fail the way a full disk would: mkstemp raises.
        def _mkstemp_enospc(*_args: Any, **_kwargs: Any) -> "tuple[int, str]":
            raise OSError(28, "No space left on device")

        clean_env.setattr("anthropic.lib.credentials._providers.tempfile.mkstemp", _mkstemp_enospc)
        with pytest.raises(OSError, match="No space left") as exc_info:
            CredentialsFile()()
        _assert_not_in_sdk_frame_locals(
            exc_info.value, "rt-SECRET", "old-access-SECRET", _SECRET_MINTED, "rt-NEW-SECRET"
        )

    def test_oneshot_exchange_failure_does_not_retain_assertion(self) -> None:
        """`exchange_federation_assertion` holds the caller's assertion as a
        parameter in its own (SDK-owned) frame; it is rebound to SecretStr on
        entry so a failed exchange renders it redacted. The caller's own frame
        is beyond the SDK's reach."""
        with pytest.raises(WorkloadIdentityError) as exc_info:
            exchange_federation_assertion(
                assertion=_SECRET_ASSERTION,
                federation_rule_id="fdrl_01abc",
                organization_id="org-uuid",
                base_url=BASE_URL,
                http_client=httpx2.Client(
                    transport=httpx2.MockTransport(lambda _: httpx2.Response(401, json={"error": "invalid_grant"}))
                ),
            )
        _assert_not_in_sdk_frame_locals(exc_info.value, _SECRET_ASSERTION)
