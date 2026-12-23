from __future__ import annotations

from typing import List, Optional
from typing_extensions import Required, TypedDict

from ......_types import SequenceNotStr
from .....anthropic_beta_param import AnthropicBetaParam
from .beta_claude_tag_bundle_credential_auth_update_param import BetaClaudeTagBundleCredentialAuthUpdateParam

__all__ = ["CredentialUpdateParams"]


class CredentialUpdateParams(TypedDict, total=False):
    bundle_id: Required[str]
    """The Bundle's identifier, starting with `capp_`."""

    allowed_hosts: SequenceNotStr[str]
    """The hosts to send the credential to, as the whole list.

    1 to 100 entries. An entry is a hostname, or `*.` followed by a domain.
    """

    auth: BetaClaudeTagBundleCredentialAuthUpdateParam
    """How the credential authenticates.

    Its `type` must match the credential's. For `bearer` and `basic`, it replaces
    the whole object. For `gcp_service_account_key` and `oauth2_jwt_bearer`, a field
    left out is unchanged.
    """

    display_name: str
    """A single-line name, up to 255 characters."""

    path_prefixes: Optional[SequenceNotStr[str]]
    """The starts of the paths to send the credential to, as the whole list.

    Up to 8 entries of up to 128 bytes, each starting with `/`. Null or an empty
    list allows every path.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send
    `experimental-claude-tag-2026-10-21` in this header.
    """
