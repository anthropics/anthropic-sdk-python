from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaClaudeTagBundleCredentialBasicAuthParam"]


class BetaClaudeTagBundleCredentialBasicAuthParam(TypedDict, total=False):
    """Send a username and password by HTTP Basic authentication."""

    password: Required[str]
    """The password, up to 8,192 bytes. It can be empty. Never returned."""

    type: Required[Literal["basic"]]

    username: Required[str]
    """The username, 1 to 512 bytes. Never returned."""
