from __future__ import annotations

import pytest

from anthropic._utils._httpx import is_ipv6_hostname, get_environment_proxies


@pytest.mark.parametrize(
    ("hostname", "expected"),
    [
        ("::1", True),
        ("::1/128", True),
        ("[::1]", True),
        ("[::1]/128", True),
        ("[::1]:8080", True),
        ("[2001:db8::1]", True),
        ("127.0.0.1", False),
        ("localhost", False),
        ("[not-ipv6]", False),
        ("[::1]:badport", False),
        ("[::1", False),
    ],
)
def test_is_ipv6_hostname(hostname: str, expected: bool) -> None:
    assert is_ipv6_hostname(hostname) is expected


@pytest.mark.parametrize(
    ("no_proxy", "expected_key"),
    [
        ("::1", "all://[::1]"),
        ("::1/128", "all://[::1]/128"),
        ("[::1]", "all://[::1]"),
        ("[2001:db8::1]", "all://[2001:db8::1]"),
        ("[::1]/128", "all://[::1]/128"),
        ("[::1]:8080", "all://[::1]:8080"),
    ],
)
def test_get_environment_proxies_ipv6_no_proxy(
    monkeypatch: pytest.MonkeyPatch,
    no_proxy: str,
    expected_key: str,
) -> None:
    monkeypatch.setattr(
        "anthropic._utils._httpx.getproxies",
        lambda: {"https": "http://127.0.0.1:9", "no": no_proxy},
    )
    mounts = get_environment_proxies()
    assert mounts == {
        "https://": "http://127.0.0.1:9",
        expected_key: None,
    }


def test_get_environment_proxies_mixed_no_proxy(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "anthropic._utils._httpx.getproxies",
        lambda: {"https": "http://127.0.0.1:9", "no": "127.0.0.1,::1,[::1],localhost"},
    )
    mounts = get_environment_proxies()
    assert mounts == {
        "https://": "http://127.0.0.1:9",
        "all://127.0.0.1": None,
        "all://[::1]": None,
        "all://localhost": None,
    }
