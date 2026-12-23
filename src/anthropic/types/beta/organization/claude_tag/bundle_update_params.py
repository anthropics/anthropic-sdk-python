from __future__ import annotations

from typing import List, Optional
from typing_extensions import TypedDict

from ....anthropic_beta_param import AnthropicBetaParam

__all__ = ["BundleUpdateParams"]


class BundleUpdateParams(TypedDict, total=False):
    description: Optional[str]
    """What the Bundle is for, up to 2,000 bytes (UTF-8).

    Leading and trailing white space is removed. Null or blank clears it.
    """

    display_name: str
    """The Bundle's name: a single line of up to 200 bytes (UTF-8) that is not blank.

    Another Bundle can have the same name.
    """

    instructions: Optional[str]
    """
    Instructions for Claude, up to 10,000 bytes (UTF-8), added to the instructions
    of every session that can use the Bundle. Null or an empty string clears them.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send
    `experimental-claude-tag-2026-10-21` in this header.
    """
