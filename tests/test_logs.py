from __future__ import annotations

import logging

import pytest

from anthropic import Anthropic
from anthropic._models import FinalRequestOptions


@pytest.mark.parametrize(
    "name",
    [
        "Authorization",
        "Proxy-Authorization",
        "api-key",
        "X-Api-Key",
        "x-api-key",
        "X-Amz-Security-Token",
        "Cookie",
        "Set-Cookie",
    ],
)
def test_credentials_in_request_headers_are_not_logged(name: str, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG, logger="anthropic")

    with Anthropic(base_url="http://127.0.0.1:4010", api_key="client-key") as client:
        request = client._build_request(
            FinalRequestOptions(method="post", url="/foo", headers={name: "request-secret", "X-Foo": "bar"})
        )

    assert request.headers[name] == "request-secret"
    assert "Request options" in caplog.text
    assert "request-secret" not in caplog.text
    assert f"'{name}': '<REDACTED>'" in caplog.text
    assert "'X-Foo': 'bar'" in caplog.text
