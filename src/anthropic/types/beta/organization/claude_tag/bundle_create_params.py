from __future__ import annotations

from typing import List, Optional
from typing_extensions import Required, TypedDict

from ....anthropic_beta_param import AnthropicBetaParam

__all__ = ["BundleCreateParams"]


class BundleCreateParams(TypedDict, total=False):
    display_name: Required[str]
    """The Bundle's name: a single line of up to 200 bytes (UTF-8) that is not blank.

    Another Bundle can have the same name.
    """

    description: Optional[str]
    """What the Bundle is for, up to 2,000 bytes (UTF-8).

    Leading and trailing white space is removed. If null or blank, the Bundle has no
    description.
    """

    instructions: Optional[str]
    """
    Instructions for Claude, up to 10,000 bytes (UTF-8), added to the instructions
    of every session that can use the Bundle. If null or empty, the Bundle has no
    instructions.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send
    `experimental-claude-tag-2026-10-21` in this header.
    """
