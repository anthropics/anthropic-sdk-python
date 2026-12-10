from __future__ import annotations

import os
import re
import pathlib
from typing import Any, Iterator, cast
from datetime import datetime, timezone, timedelta
from collections.abc import Awaitable

import boto3
import httpx2
import pytest
import time_machine
from botocore.auth import SigV4Auth
from botocore.utils import ContainerMetadataFetcher
from botocore.awsrequest import AWSRequest
from botocore.exceptions import EndpointConnectionError, CredentialRetrievalError
from botocore.credentials import Credentials, RefreshableCredentials

from anthropic import (
    AnthropicAWS,
    AnthropicBedrock,
    AsyncAnthropicAWS,
    APIConnectionError,
    AsyncAnthropicBedrock,
    AnthropicBedrockMantle,
    AsyncAnthropicBedrockMantle,
)
from anthropic._base_client import BaseClient
from anthropic.lib.aws._auth import _get_session, get_auth_headers
from anthropic.lib.aws._credentials import (
    resolve_region,
    resolve_api_key,
    resolve_base_url,
    resolve_auth_mode,
    resolve_workspace_id,
    validate_credentials,
)

from .utils import LOST_CONNECTION_ANSWERS, low_retry_timeout, server_that_answers

# --- validate_credentials ---


class TestValidateCredentials:
    def test_both_provided_passes(self) -> None:
        validate_credentials(aws_access_key="AKID", aws_secret_key="secret")

    def test_neither_provided_passes(self) -> None:
        validate_credentials(aws_access_key=None, aws_secret_key=None)

    def test_access_key_only_raises(self) -> None:
        with pytest.raises(ValueError, match="aws_access_key.*without.*aws_secret_key"):
            validate_credentials(aws_access_key="AKID", aws_secret_key=None)

    def test_secret_key_only_raises(self) -> None:
        with pytest.raises(ValueError, match="aws_secret_key.*without.*aws_access_key"):
            validate_credentials(aws_access_key=None, aws_secret_key="secret")


# --- resolve_auth_mode ---


class TestResolveAuthMode:
    def test_explicit_auth_mode_sigv4_overrides_env_api_key(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ANTHROPIC_AWS_API_KEY", "env-key")
        assert (
            resolve_auth_mode(
                auth_mode="sigv4",
                api_key=None,
                aws_access_key=None,
                aws_secret_key=None,
                aws_profile=None,
            )
            is True
        )

    def test_explicit_auth_mode_api_key_overrides_creds(self) -> None:
        assert (
            resolve_auth_mode(
                auth_mode="api_key",
                api_key="my-key",
                aws_access_key="AKID",
                aws_secret_key="secret",
                aws_profile=None,
            )
            is False
        )
    def test_api_key_arg_returns_false(self) -> None:
        assert (
            resolve_auth_mode(
                api_key="key",
                aws_access_key=None,
                aws_secret_key=None,
                aws_profile=None,
            )
            is False
        )

    def test_explicit_creds_returns_true(self) -> None:
        assert (
            resolve_auth_mode(
                api_key=None,
                aws_access_key="AKID",
                aws_secret_key="secret",
                aws_profile=None,
            )
            is True
        )

    def test_access_key_alone_returns_true(self) -> None:
        assert (
            resolve_auth_mode(
                api_key=None,
                aws_access_key="AKID",
                aws_secret_key=None,
                aws_profile=None,
            )
            is True
        )

    def test_profile_returns_true(self) -> None:
        assert (
            resolve_auth_mode(
                api_key=None,
                aws_access_key=None,
                aws_secret_key=None,
                aws_profile="my-profile",
            )
            is True
        )

    def test_env_api_key_returns_false(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ANTHROPIC_AWS_API_KEY", "env-key")
        assert (
            resolve_auth_mode(
                api_key=None,
                aws_access_key=None,
                aws_secret_key=None,
                aws_profile=None,
            )
            is False
        )

    def test_no_args_no_env_defaults_to_sigv4(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("ANTHROPIC_AWS_API_KEY", raising=False)
        assert (
            resolve_auth_mode(
                api_key=None,
                aws_access_key=None,
                aws_secret_key=None,
                aws_profile=None,
            )
            is True
        )

    def test_explicit_creds_suppress_env_api_key(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ANTHROPIC_AWS_API_KEY", "env-key")
        assert (
            resolve_auth_mode(
                api_key=None,
                aws_access_key="AKID",
                aws_secret_key="secret",
                aws_profile=None,
            )
            is True
        )

    def test_profile_suppresses_env_api_key(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ANTHROPIC_AWS_API_KEY", "env-key")
        assert (
            resolve_auth_mode(
                api_key=None,
                aws_access_key=None,
                aws_secret_key=None,
                aws_profile="my-profile",
            )
            is True
        )

    def test_api_key_arg_beats_explicit_creds(self) -> None:
        """api_key constructor arg takes highest precedence."""
        assert (
            resolve_auth_mode(
                api_key="key",
                aws_access_key="AKID",
                aws_secret_key="secret",
                aws_profile=None,
            )
            is False
        )

    def test_custom_env_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("AWS_BEARER_TOKEN_BEDROCK", "mantle-key")
        monkeypatch.delenv("ANTHROPIC_AWS_API_KEY", raising=False)
        assert (
            resolve_auth_mode(
                api_key=None,
                aws_access_key=None,
                aws_secret_key=None,
                aws_profile=None,
                api_key_env_vars=("AWS_BEARER_TOKEN_BEDROCK",),
            )
            is False
        )

    def test_custom_env_var_not_set_defaults_to_sigv4(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("AWS_BEARER_TOKEN_BEDROCK", raising=False)
        monkeypatch.delenv("ANTHROPIC_AWS_API_KEY", raising=False)
        assert (
            resolve_auth_mode(
                api_key=None,
                aws_access_key=None,
                aws_secret_key=None,
                aws_profile=None,
                api_key_env_vars=("AWS_BEARER_TOKEN_BEDROCK",),
            )
            is True
        )

    def test_env_var_fallback_chain_first_wins(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """First env var in the chain takes priority."""
        monkeypatch.setenv("AWS_BEARER_TOKEN_BEDROCK", "mantle-key")
        monkeypatch.setenv("ANTHROPIC_AWS_API_KEY", "aws-key")
        assert (
            resolve_auth_mode(
                api_key=None,
                aws_access_key=None,
                aws_secret_key=None,
                aws_profile=None,
                api_key_env_vars=("AWS_BEARER_TOKEN_BEDROCK", "ANTHROPIC_AWS_API_KEY"),
            )
            is False
        )

    def test_env_var_fallback_chain_falls_through(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Falls back to second env var when first is not set."""
        monkeypatch.delenv("AWS_BEARER_TOKEN_BEDROCK", raising=False)
        monkeypatch.setenv("ANTHROPIC_AWS_API_KEY", "aws-key")
        assert (
            resolve_auth_mode(
                api_key=None,
                aws_access_key=None,
                aws_secret_key=None,
                aws_profile=None,
                api_key_env_vars=("AWS_BEARER_TOKEN_BEDROCK", "ANTHROPIC_AWS_API_KEY"),
            )
            is False
        )

    def test_env_var_fallback_chain_none_set(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Defaults to SigV4 when no env vars in the chain are set."""
        monkeypatch.delenv("AWS_BEARER_TOKEN_BEDROCK", raising=False)
        monkeypatch.delenv("ANTHROPIC_AWS_API_KEY", raising=False)
        assert (
            resolve_auth_mode(
                api_key=None,
                aws_access_key=None,
                aws_secret_key=None,
                aws_profile=None,
                api_key_env_vars=("AWS_BEARER_TOKEN_BEDROCK", "ANTHROPIC_AWS_API_KEY"),
            )
            is True
        )


# --- resolve_api_key ---


class TestResolveApiKey:
    def test_returns_arg_when_provided(self) -> None:
        assert resolve_api_key(api_key="arg-key", use_sigv4=False) == "arg-key"

    def test_returns_none_for_sigv4(self) -> None:
        assert resolve_api_key(api_key=None, use_sigv4=True) is None

    def test_returns_env_when_not_sigv4(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ANTHROPIC_AWS_API_KEY", "env-key")
        assert resolve_api_key(api_key=None, use_sigv4=False) == "env-key"

    def test_returns_none_when_not_sigv4_and_no_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("ANTHROPIC_AWS_API_KEY", raising=False)
        assert resolve_api_key(api_key=None, use_sigv4=False) is None

    def test_arg_takes_precedence_over_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ANTHROPIC_AWS_API_KEY", "env-key")
        assert resolve_api_key(api_key="arg-key", use_sigv4=False) == "arg-key"

    def test_sigv4_ignores_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ANTHROPIC_AWS_API_KEY", "env-key")
        assert resolve_api_key(api_key=None, use_sigv4=True) is None

    def test_custom_env_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("AWS_BEARER_TOKEN_BEDROCK", "mantle-key")
        assert (
            resolve_api_key(
                api_key=None,
                use_sigv4=False,
                api_key_env_vars=("AWS_BEARER_TOKEN_BEDROCK",),
            )
            == "mantle-key"
        )

    def test_env_var_fallback_chain_first_wins(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("AWS_BEARER_TOKEN_BEDROCK", "mantle-key")
        monkeypatch.setenv("ANTHROPIC_AWS_API_KEY", "aws-key")
        assert (
            resolve_api_key(
                api_key=None,
                use_sigv4=False,
                api_key_env_vars=("AWS_BEARER_TOKEN_BEDROCK", "ANTHROPIC_AWS_API_KEY"),
            )
            == "mantle-key"
        )

    def test_env_var_fallback_chain_falls_through(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("AWS_BEARER_TOKEN_BEDROCK", raising=False)
        monkeypatch.setenv("ANTHROPIC_AWS_API_KEY", "aws-key")
        assert (
            resolve_api_key(
                api_key=None,
                use_sigv4=False,
                api_key_env_vars=("AWS_BEARER_TOKEN_BEDROCK", "ANTHROPIC_AWS_API_KEY"),
            )
            == "aws-key"
        )


# --- resolve_region ---


class TestResolveRegion:
    def test_returns_arg_when_provided(self) -> None:
        assert resolve_region("us-west-2") == "us-west-2"

    def test_returns_aws_region_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("AWS_REGION", "eu-west-1")
        assert resolve_region(None) == "eu-west-1"

    def test_returns_aws_default_region_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("AWS_REGION", raising=False)
        monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-southeast-1")
        assert resolve_region(None) == "ap-southeast-1"

    def test_aws_region_takes_precedence_over_default(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("AWS_REGION", "us-east-1")
        monkeypatch.setenv("AWS_DEFAULT_REGION", "us-west-2")
        assert resolve_region(None) == "us-east-1"

    def test_arg_takes_precedence_over_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("AWS_REGION", "us-east-1")
        assert resolve_region("eu-central-1") == "eu-central-1"

    def test_returns_none_when_no_source(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("AWS_REGION", raising=False)
        monkeypatch.delenv("AWS_DEFAULT_REGION", raising=False)
        assert resolve_region(None) is None


# --- resolve_workspace_id ---


class TestResolveWorkspaceId:
    def test_returns_arg_when_provided(self) -> None:
        assert resolve_workspace_id("ws-123") == "ws-123"

    def test_returns_env_when_no_arg(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ANTHROPIC_AWS_WORKSPACE_ID", "env-ws")
        assert resolve_workspace_id(None) == "env-ws"

    def test_returns_none_when_no_source(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("ANTHROPIC_AWS_WORKSPACE_ID", raising=False)
        assert resolve_workspace_id(None) is None

    def test_arg_takes_precedence_over_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ANTHROPIC_AWS_WORKSPACE_ID", "env-ws")
        assert resolve_workspace_id("arg-ws") == "arg-ws"

    def test_custom_env_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ANTHROPIC_BEDROCK_MANTLE_WORKSPACE_ID", "mantle-ws")
        assert (
            resolve_workspace_id(
                None,
                workspace_id_env_vars=("ANTHROPIC_BEDROCK_MANTLE_WORKSPACE_ID",),
            )
            == "mantle-ws"
        )

    def test_env_var_fallback_chain_first_wins(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ANTHROPIC_BEDROCK_MANTLE_WORKSPACE_ID", "mantle-ws")
        monkeypatch.setenv("ANTHROPIC_AWS_WORKSPACE_ID", "aws-ws")
        assert (
            resolve_workspace_id(
                None,
                workspace_id_env_vars=("ANTHROPIC_BEDROCK_MANTLE_WORKSPACE_ID", "ANTHROPIC_AWS_WORKSPACE_ID"),
            )
            == "mantle-ws"
        )

    def test_env_var_fallback_chain_falls_through(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("ANTHROPIC_BEDROCK_MANTLE_WORKSPACE_ID", raising=False)
        monkeypatch.setenv("ANTHROPIC_AWS_WORKSPACE_ID", "aws-ws")
        assert (
            resolve_workspace_id(
                None,
                workspace_id_env_vars=("ANTHROPIC_BEDROCK_MANTLE_WORKSPACE_ID", "ANTHROPIC_AWS_WORKSPACE_ID"),
            )
            == "aws-ws"
        )

    def test_env_var_fallback_chain_none_set(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("ANTHROPIC_BEDROCK_MANTLE_WORKSPACE_ID", raising=False)
        monkeypatch.delenv("ANTHROPIC_AWS_WORKSPACE_ID", raising=False)
        assert (
            resolve_workspace_id(
                None,
                workspace_id_env_vars=("ANTHROPIC_BEDROCK_MANTLE_WORKSPACE_ID", "ANTHROPIC_AWS_WORKSPACE_ID"),
            )
            is None
        )


# --- get_auth_headers ---


class TestResolveBaseUrl:
    def test_returns_arg_when_provided(self) -> None:
        assert resolve_base_url("https://custom.example.com", region="us-east-1") == "https://custom.example.com"

    def test_returns_env_when_no_arg(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ANTHROPIC_AWS_BASE_URL", "https://env-gateway.example.com")
        assert resolve_base_url(None, region="us-east-1") == "https://env-gateway.example.com"

    def test_derives_from_region(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("ANTHROPIC_AWS_BASE_URL", raising=False)
        assert resolve_base_url(None, region="us-west-2") == "https://aws-external-anthropic.us-west-2.api.aws"

    def test_returns_none_when_no_source(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("ANTHROPIC_AWS_BASE_URL", raising=False)
        assert resolve_base_url(None, region=None) is None

    def test_arg_takes_precedence_over_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ANTHROPIC_AWS_BASE_URL", "https://env-gateway.example.com")
        assert resolve_base_url("https://arg.example.com", region="us-east-1") == "https://arg.example.com"

    def test_env_takes_precedence_over_region(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ANTHROPIC_AWS_BASE_URL", "https://env-gateway.example.com")
        assert resolve_base_url(None, region="us-east-1") == "https://env-gateway.example.com"

    def test_custom_url_template(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("ANTHROPIC_AWS_BASE_URL", raising=False)
        assert (
            resolve_base_url(
                None,
                region="us-east-1",
                url_template="https://bedrock-mantle.{region}.api.aws/anthropic",
            )
            == "https://bedrock-mantle.us-east-1.api.aws/anthropic"
        )

    def test_custom_env_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ANTHROPIC_BEDROCK_MANTLE_BASE_URL", "https://mantle.example.com")
        assert (
            resolve_base_url(
                None,
                region="us-east-1",
                base_url_env_vars=("ANTHROPIC_BEDROCK_MANTLE_BASE_URL",),
            )
            == "https://mantle.example.com"
        )

    def test_env_var_fallback_chain(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("ANTHROPIC_BEDROCK_MANTLE_BASE_URL", raising=False)
        monkeypatch.setenv("ANTHROPIC_AWS_BASE_URL", "https://aws-fallback.example.com")
        assert (
            resolve_base_url(
                None,
                region="us-east-1",
                base_url_env_vars=("ANTHROPIC_BEDROCK_MANTLE_BASE_URL", "ANTHROPIC_AWS_BASE_URL"),
            )
            == "https://aws-fallback.example.com"
        )


class TestGetAuthHeaders:
    def test_uses_service_name_parameter(self) -> None:
        """service_name is passed through to SigV4Auth, not hardcoded."""
        headers = get_auth_headers(
            method="POST",
            url="https://gateway.us-east-1.api.aws/v1/messages",
            headers=httpx2.Headers({"content-type": "application/json"}),
            aws_access_key="AKIAIOSFODNN7EXAMPLE",
            aws_secret_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            aws_session_token=None,
            region="us-east-1",
            profile=None,
            data='{"hello": "world"}',
            service_name="aws-external-anthropic",
        )
        assert "Authorization" in headers
        assert "aws-external-anthropic" in headers["Authorization"]

    def test_different_service_name(self) -> None:
        """Mantle uses a different service name for SigV4 signing."""
        headers = get_auth_headers(
            method="POST",
            url="https://bedrock-mantle.us-east-1.api.aws/anthropic/v1/messages",
            headers=httpx2.Headers({"content-type": "application/json"}),
            aws_access_key="AKIAIOSFODNN7EXAMPLE",
            aws_secret_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            aws_session_token=None,
            region="us-east-1",
            profile=None,
            data='{"hello": "world"}',
            service_name="bedrock-mantle",
        )
        assert "Authorization" in headers
        assert "bedrock-mantle" in headers["Authorization"]
        assert "aws-external-anthropic" not in headers["Authorization"]

    def test_returns_authorization_and_date_headers(self) -> None:
        headers = get_auth_headers(
            method="POST",
            url="https://gateway.us-east-1.api.aws/v1/messages",
            headers=httpx2.Headers({"content-type": "application/json"}),
            aws_access_key="AKIAIOSFODNN7EXAMPLE",
            aws_secret_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            aws_session_token=None,
            region="us-east-1",
            profile=None,
            data='{"hello": "world"}',
            service_name="aws-external-anthropic",
        )
        assert "Authorization" in headers
        assert headers["Authorization"].startswith("AWS4-HMAC-SHA256")
        assert "X-Amz-Date" in headers

    def test_includes_security_token_header(self) -> None:
        headers = get_auth_headers(
            method="POST",
            url="https://gateway.us-east-1.api.aws/v1/messages",
            headers=httpx2.Headers({"content-type": "application/json"}),
            aws_access_key="AKIAIOSFODNN7EXAMPLE",
            aws_secret_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            aws_session_token="FwoGZXIvYXdzEBYaDH7example",
            region="us-east-1",
            profile=None,
            data='{"hello": "world"}',
            service_name="aws-external-anthropic",
        )
        assert headers.get("X-Amz-Security-Token") == "FwoGZXIvYXdzEBYaDH7example"

    def test_strips_connection_header(self) -> None:
        """Connection header must not be signed (may be stripped by proxies)."""
        headers = get_auth_headers(
            method="POST",
            url="https://gateway.us-east-1.api.aws/v1/messages",
            headers=httpx2.Headers({"content-type": "application/json", "connection": "keep-alive"}),
            aws_access_key="AKIAIOSFODNN7EXAMPLE",
            aws_secret_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            aws_session_token=None,
            region="us-east-1",
            profile=None,
            data='{"hello": "world"}',
            service_name="aws-external-anthropic",
        )
        # The signed headers in Authorization should not include "connection"
        auth = headers["Authorization"]
        signed_headers_match = re.search(r"SignedHeaders=([^,]+)", auth)
        assert signed_headers_match is not None
        signed_headers = signed_headers_match.group(1).split(";")
        assert "connection" not in signed_headers

    def test_handles_null_body(self) -> None:
        headers = get_auth_headers(
            method="GET",
            url="https://gateway.us-east-1.api.aws/v1/models",
            headers=httpx2.Headers({}),
            aws_access_key="AKIAIOSFODNN7EXAMPLE",
            aws_secret_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            aws_session_token=None,
            region="us-east-1",
            profile=None,
            data=None,
            service_name="aws-external-anthropic",
        )
        assert "Authorization" in headers

    def test_includes_query_params_in_signing(self) -> None:
        """URL query params must be part of the signed request."""
        headers_with_query = get_auth_headers(
            method="GET",
            url="https://gateway.us-east-1.api.aws/v1/models?limit=10",
            headers=httpx2.Headers({}),
            aws_access_key="AKIAIOSFODNN7EXAMPLE",
            aws_secret_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            aws_session_token=None,
            region="us-east-1",
            profile=None,
            data=None,
            service_name="aws-external-anthropic",
        )
        headers_without_query = get_auth_headers(
            method="GET",
            url="https://gateway.us-east-1.api.aws/v1/models",
            headers=httpx2.Headers({}),
            aws_access_key="AKIAIOSFODNN7EXAMPLE",
            aws_secret_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            aws_session_token=None,
            region="us-east-1",
            profile=None,
            data=None,
            service_name="aws-external-anthropic",
        )
        # Different URLs should produce different signatures
        assert headers_with_query["Authorization"] != headers_without_query["Authorization"]

    def test_uppercases_method(self) -> None:
        """Method should be uppercased for signing."""
        headers = get_auth_headers(
            method="post",
            url="https://gateway.us-east-1.api.aws/v1/messages",
            headers=httpx2.Headers({}),
            aws_access_key="AKIAIOSFODNN7EXAMPLE",
            aws_secret_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            aws_session_token=None,
            region="us-east-1",
            profile=None,
            data="{}",
            service_name="aws-external-anthropic",
        )
        assert "Authorization" in headers

    def test_raises_on_missing_credentials(self, monkeypatch: pytest.MonkeyPatch) -> None:
        class NoCredentialsSession:
            region_name = "us-east-1"

            def get_credentials(self) -> None:
                return None

        def fake_get_session(**_kwargs: object) -> NoCredentialsSession:
            return NoCredentialsSession()

        monkeypatch.setattr("anthropic.lib.aws._auth._get_session", fake_get_session)

        with pytest.raises(RuntimeError, match="Could not resolve AWS credentials"):
            get_auth_headers(
                method="POST",
                url="https://gateway.us-east-1.api.aws/v1/messages",
                headers=httpx2.Headers({}),
                aws_access_key=None,
                aws_secret_key=None,
                aws_session_token=None,
                region="us-east-1",
                profile=None,
                data="{}",
                service_name="aws-external-anthropic",
            )


# --- credentials that renew ---

SIGV4_CLIENTS = {
    "aws-external-anthropic": (AnthropicAWS, AsyncAnthropicAWS),
    "bedrock": (AnthropicBedrock, AsyncAnthropicBedrock),
    "bedrock-mantle": (AnthropicBedrockMantle, AsyncAnthropicBedrockMantle),
}


@pytest.mark.parametrize("short_lived", [True, False], ids=["short-lived", "static"])
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
@pytest.mark.parametrize("service_name", SIGV4_CLIENTS)
async def test_signs_with_one_set_of_credentials(
    service_name: str, sync: bool, short_lived: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    renewals = 0

    def renew() -> dict[str, str]:
        nonlocal renewals
        renewals += 1
        return {
            "access_key": f"example-access-key-{renewals}",
            "secret_key": f"example-secret-key-{renewals}",
            "token": f"example-session-token-{renewals}",
            # `botocore` renews credentials with under 15 minutes left each time one of their values is read.
            "expiry_time": (datetime.now(timezone.utc) + timedelta(minutes=14)).isoformat(),
        }

    requests: list[httpx2.Request] = []

    def respond(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(200, json={"foo": "bar"})

    for name in ("ANTHROPIC_AWS_API_KEY", "AWS_BEARER_TOKEN_BEDROCK"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("ANTHROPIC_AWS_WORKSPACE_ID", "ws-123")

    with time_machine.travel("2026-01-02T03:04:05Z", tick=False):
        credentials = (
            RefreshableCredentials.create_from_metadata(renew(), renew, "example")
            if short_lived
            else Credentials("example-access-key-0", "example-secret-key-0", "example-session-token-0")
        )

        def get_credentials(_session: boto3.Session) -> Credentials:
            return credentials

        monkeypatch.setattr(boto3.Session, "get_credentials", get_credentials)

        http_client = (httpx2.Client if sync else httpx2.AsyncClient)(transport=httpx2.MockTransport(respond))
        message = (
            SIGV4_CLIENTS[service_name][0 if sync else 1](aws_region="us-east-1", http_client=cast(Any, http_client))
        ).messages.create(max_tokens=1, model="claude-haiku-4-5", messages=[{"role": "user", "content": "hi"}])
        if not sync:
            await cast("Awaitable[object]", message)

        [request] = requests
        used = re.search(r"Credential=example-access-key-(\d+)/", request.headers["authorization"])
        assert used is not None
        added = {"authorization", "x-amz-date", "x-amz-security-token"}
        expected = AWSRequest(
            method=request.method,
            url=str(request.url),
            headers={name: value for name, value in request.headers.items() if name not in {*added, "connection"}},
            data=request.content,
        )
        SigV4Auth(
            Credentials(
                f"example-access-key-{used[1]}", f"example-secret-key-{used[1]}", f"example-session-token-{used[1]}"
            ),
            service_name,
            "us-east-1",
        ).add_auth(expected)

    assert {name: request.headers[name] for name in added} == {name: expected.headers[name] for name in added}


# --- credentials endpoint ---

REFUSAL = b"HTTP/1.1 403 Forbidden\r\nConnection: close\r\nContent-Length: 2\r\n\r\n{}"
# `botocore` asks a container credentials endpoint this many times before it gives up.
BOTOCORE_ATTEMPTS = 3


class TestCredentialsEndpoint:
    @pytest.fixture(autouse=True)
    def only_container_credentials(self, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path) -> Iterator[None]:
        for name in list(os.environ):
            if name.startswith(("AWS_", "ANTHROPIC_AWS_")):
                monkeypatch.delenv(name)
        monkeypatch.setenv("AWS_CONFIG_FILE", str(tmp_path / "config"))
        monkeypatch.setenv("AWS_SHARED_CREDENTIALS_FILE", str(tmp_path / "credentials"))
        monkeypatch.setattr(ContainerMetadataFetcher, "SLEEP_TIME", 0)
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", low_retry_timeout)

        # A cached session keeps the credentials and the config of the test that made it.
        forget_sessions = cast(Any, _get_session).cache_clear
        forget_sessions()
        yield
        forget_sessions()

    @pytest.mark.parametrize("answer", LOST_CONNECTION_ANSWERS)
    def test_lost_connection_raises_connection_error(self, monkeypatch: pytest.MonkeyPatch, answer: bytes) -> None:
        with server_that_answers(answer) as (url, paths):
            monkeypatch.setenv("AWS_CONTAINER_CREDENTIALS_FULL_URI", url)
            client = AnthropicAWS(aws_region="us-east-1", workspace_id="ws-123", max_retries=1)
            with pytest.raises(APIConnectionError) as exc_info:
                client.messages.create(
                    max_tokens=1, model="claude-haiku-4-5", messages=[{"role": "user", "content": "hi"}]
                )

        assert str(exc_info.value) == "Could not get AWS credentials"
        assert isinstance(exc_info.value.__cause__, CredentialRetrievalError)
        assert exc_info.value.request.url == "https://aws-external-anthropic.us-east-1.api.aws/v1/messages"
        assert len(paths) == 2 * BOTOCORE_ATTEMPTS

    @pytest.mark.parametrize("answer", LOST_CONNECTION_ANSWERS)
    async def test_async_lost_connection_raises_connection_error(
        self, monkeypatch: pytest.MonkeyPatch, answer: bytes
    ) -> None:
        with server_that_answers(answer) as (url, paths):
            monkeypatch.setenv("AWS_CONTAINER_CREDENTIALS_FULL_URI", url)
            client = AsyncAnthropicAWS(aws_region="us-east-1", workspace_id="ws-123", max_retries=1)
            with pytest.raises(APIConnectionError) as exc_info:
                await client.messages.create(
                    max_tokens=1, model="claude-haiku-4-5", messages=[{"role": "user", "content": "hi"}]
                )

        assert str(exc_info.value) == "Could not get AWS credentials"
        assert isinstance(exc_info.value.__cause__, CredentialRetrievalError)
        assert exc_info.value.request.url == "https://aws-external-anthropic.us-east-1.api.aws/v1/messages"
        assert len(paths) == 2 * BOTOCORE_ATTEMPTS

    def test_connection_error_leaves_out_url_that_its_cause_quotes(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("AWS_CONTAINER_CREDENTIALS_FULL_URI", "http://user:pw-dummy@127.0.0.1:1/creds")
        client = AnthropicAWS(aws_region="us-east-1", workspace_id="ws-123", max_retries=0)
        with pytest.raises(APIConnectionError) as exc_info:
            client.messages.create(max_tokens=1, model="claude-haiku-4-5", messages=[{"role": "user", "content": "hi"}])

        assert "pw-dummy" in str(exc_info.value.__cause__)
        assert str(exc_info.value) == "Could not get AWS credentials"

    def test_refusal_keeps_its_error(self, monkeypatch: pytest.MonkeyPatch) -> None:
        with server_that_answers(REFUSAL) as (url, paths):
            monkeypatch.setenv("AWS_CONTAINER_CREDENTIALS_FULL_URI", url)
            client = AnthropicAWS(aws_region="us-east-1", workspace_id="ws-123")
            with pytest.raises(CredentialRetrievalError, match="non 200 response"):
                client.messages.create(
                    max_tokens=1, model="claude-haiku-4-5", messages=[{"role": "user", "content": "hi"}]
                )

        assert len(paths) == BOTOCORE_ATTEMPTS

    async def test_async_refusal_keeps_its_error(self, monkeypatch: pytest.MonkeyPatch) -> None:
        with server_that_answers(REFUSAL) as (url, paths):
            monkeypatch.setenv("AWS_CONTAINER_CREDENTIALS_FULL_URI", url)
            client = AsyncAnthropicAWS(aws_region="us-east-1", workspace_id="ws-123")
            with pytest.raises(CredentialRetrievalError, match="non 200 response"):
                await client.messages.create(
                    max_tokens=1, model="claude-haiku-4-5", messages=[{"role": "user", "content": "hi"}]
                )

        assert len(paths) == BOTOCORE_ATTEMPTS

    def test_refusal_ignores_the_connection_error_the_caller_is_handling(self, monkeypatch: pytest.MonkeyPatch) -> None:
        with server_that_answers(REFUSAL) as (url, _):
            monkeypatch.setenv("AWS_CONTAINER_CREDENTIALS_FULL_URI", url)
            client = AnthropicAWS(aws_region="us-east-1", workspace_id="ws-123")
            try:
                raise EndpointConnectionError(endpoint_url="https://example.com")
            except EndpointConnectionError:
                with pytest.raises(CredentialRetrievalError, match="non 200 response"):
                    client.messages.create(
                        max_tokens=1, model="claude-haiku-4-5", messages=[{"role": "user", "content": "hi"}]
                    )
