from __future__ import annotations

from typing import List
from typing_extensions import Required, TypedDict

from .....anthropic_beta_param import AnthropicBetaParam
from .beta_claude_tag_bundle_domain_match_param import BetaClaudeTagBundleDomainMatchParam
from .beta_claude_tag_bundle_domain_action_param import BetaClaudeTagBundleDomainActionParam

__all__ = ["DomainCreateParams"]


class DomainCreateParams(TypedDict, total=False):
    action: Required[BetaClaudeTagBundleDomainActionParam]
    """What happens to those requests."""

    match: Required[BetaClaudeTagBundleDomainMatchParam]
    """The requests to cover."""

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send
    `experimental-claude-tag-2026-10-21` in this header.
    """
