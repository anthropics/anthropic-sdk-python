from __future__ import annotations

from typing import Union
from typing_extensions import TypeAlias

from .beta_claude_tag_bundle_domain_allow_param import BetaClaudeTagBundleDomainAllowParam
from .beta_claude_tag_bundle_domain_block_param import BetaClaudeTagBundleDomainBlockParam

__all__ = ["BetaClaudeTagBundleDomainActionParam"]

BetaClaudeTagBundleDomainActionParam: TypeAlias = Union[
    BetaClaudeTagBundleDomainAllowParam, BetaClaudeTagBundleDomainBlockParam
]
"""What happens to the requests. More types can be added."""
