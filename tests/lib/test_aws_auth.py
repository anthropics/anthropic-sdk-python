from __future__ import annotations

import os
import pathlib
from typing import Any, Iterator, cast

import pytest
from botocore.utils import ContainerMetadataFetcher
from botocore.exceptions import EndpointConnectionError, CredentialRetrievalError

from anthropic import (
    AnthropicAWS,
    AsyncAnthropicAWS,
    APIConnectionError,
)
from anthropic._base_client import BaseClient
from anthropic._cloud_clients.aws._auth import _get_session

from .utils import LOST_CONNECTION_ANSWERS, low_retry_timeout, server_that_answers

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
