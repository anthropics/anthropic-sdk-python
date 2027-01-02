from typing import Union
from typing_extensions import Annotated, TypeAlias

from ......_models import UnionDiscriminator
from .beta_claude_tag_bundle_domain_allow import BetaClaudeTagBundleDomainAllow
from .beta_claude_tag_bundle_domain_block import BetaClaudeTagBundleDomainBlock

__all__ = ["BetaClaudeTagBundleDomainAction"]

BetaClaudeTagBundleDomainAction: TypeAlias = Annotated[
    Union[BetaClaudeTagBundleDomainAllow, BetaClaudeTagBundleDomainBlock], UnionDiscriminator("type")
]
"""What happens to the requests. More types can be added."""
