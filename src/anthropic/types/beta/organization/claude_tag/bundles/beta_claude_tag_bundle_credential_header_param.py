from __future__ import annotations

from typing_extensions import Required, TypedDict

__all__ = ["BetaClaudeTagBundleCredentialHeaderParam"]


class BetaClaudeTagBundleCredentialHeaderParam(TypedDict, total=False):
    """A header for a credential to send."""

    name: Required[str]
    """An HTTP header name, up to 128 bytes."""

    value: Required[str]
    """The header's whole value, with any scheme, as in `Bearer sk_...`.

    Up to 8,192 bytes. Never returned.
    """
