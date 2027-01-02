from __future__ import annotations

from typing import List
from typing_extensions import Required, TypedDict

from .....anthropic_beta_param import AnthropicBetaParam

__all__ = ["ValueCreateParams"]


class ValueCreateParams(TypedDict, total=False):
    value: Required[str]
    """The value to add, 1 to 256 characters.

    A value that's already on the list, compared exactly and case-sensitively, is
    returned unchanged. If it's archived, it stays archived, so check `archived_at`
    in the response.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `ce-project-tags-2026-10-09` in
    this header.
    """
