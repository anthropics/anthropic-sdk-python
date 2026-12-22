from __future__ import annotations

from typing import List, Optional
from typing_extensions import Required, TypedDict

from ......_types import SequenceNotStr
from .....anthropic_beta_param import AnthropicBetaParam
from .beta_claude_tag_bundle_credential_auth_param import BetaClaudeTagBundleCredentialAuthParam

__all__ = ["CredentialCreateParams"]


class CredentialCreateParams(TypedDict, total=False):
    allowed_hosts: Required[SequenceNotStr[str]]
    """The hosts to send the credential to.

    1 to 100 entries. An entry is a hostname, or `*.` followed by a domain.
    """

    auth: Required[BetaClaudeTagBundleCredentialAuthParam]
    """How the credential authenticates."""

    display_name: Required[str]
    """A single-line name, up to 255 characters."""

    path_prefixes: Optional[SequenceNotStr[str]]
    """The starts of the paths to send the credential to.

    Up to 8 entries of up to 128 bytes, each starting with `/`. Null or an empty
    list allows every path.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send
    `experimental-claude-tag-2026-10-21` in this header.
    """
