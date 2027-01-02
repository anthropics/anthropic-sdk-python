from __future__ import annotations

from typing import Iterable
from typing_extensions import Literal, Required, TypedDict

from .beta_claude_tag_bundle_credential_header_param import BetaClaudeTagBundleCredentialHeaderParam

__all__ = ["BetaClaudeTagBundleCredentialBearerAuthParam"]


class BetaClaudeTagBundleCredentialBearerAuthParam(TypedDict, total=False):
    """Send fixed headers.

    Each replaces a header of the same name that the session sent.
    """

    headers: Required[Iterable[BetaClaudeTagBundleCredentialHeaderParam]]
    """The headers to send, 1 to 16."""

    type: Required[Literal["bearer"]]
