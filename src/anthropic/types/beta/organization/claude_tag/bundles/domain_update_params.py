from __future__ import annotations

from typing import List
from typing_extensions import Required, TypedDict

from .....anthropic_beta_param import AnthropicBetaParam
from .beta_claude_tag_bundle_domain_action_param import BetaClaudeTagBundleDomainActionParam
from .beta_claude_tag_bundle_domain_match_update_param import BetaClaudeTagBundleDomainMatchUpdateParam

__all__ = ["DomainUpdateParams"]


class DomainUpdateParams(TypedDict, total=False):
    bundle_id: Required[str]
    """The Bundle's identifier, starting with `capp_`."""

    action: BetaClaudeTagBundleDomainActionParam
    """What happens to those requests."""

    match: BetaClaudeTagBundleDomainMatchUpdateParam
    """The requests to cover."""

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send
    `experimental-claude-tag-2026-10-21` in this header.
    """
