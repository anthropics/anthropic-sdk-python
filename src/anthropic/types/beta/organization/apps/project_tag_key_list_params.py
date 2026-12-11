from __future__ import annotations

from typing import List, Optional
from typing_extensions import TypedDict

from ....anthropic_beta_param import AnthropicBetaParam

__all__ = ["ProjectTagKeyListParams"]


class ProjectTagKeyListParams(TypedDict, total=False):
    include_archived: bool
    """Whether to include archived tag keys. Defaults to `false`."""

    limit: int
    """Number of items to return per page.

    Defaults to `20`. Ranges from `1` to `1000`.
    """

    page: Optional[str]
    """Cursor from the previous response's `next_page`.

    Send it with the same `include_archived` as that request. Otherwise, the request
    returns `400`.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `ce-project-tags-2026-10-09` in
    this header.
    """
