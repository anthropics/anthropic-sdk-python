from __future__ import annotations

from typing import List, Optional
from typing_extensions import TypedDict

from ......_types import SequenceNotStr
from .....anthropic_beta_param import AnthropicBetaParam

__all__ = ["RepositoryUpdateParams"]


class RepositoryUpdateParams(TypedDict, total=False):
    read_only_repositories: Optional[SequenceNotStr[str]]
    """The whole list of repositories with read-only access.

    Each entry the update adds has the form `owner/repo`. Order and letter case are
    ignored. At most 1,000 distinct entries when the update adds one. Null or an
    empty list clears it.
    """

    repositories: Optional[SequenceNotStr[str]]
    """The whole list, in the forms a read returns.

    Order and letter case are ignored. At most 1,000 distinct entries when the
    update adds one. Null or an empty list clears it.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send
    `experimental-claude-tag-2026-10-21` in this header.
    """
