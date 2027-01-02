from __future__ import annotations

from typing import Optional
from typing_extensions import Literal, Required, TypedDict

from .beta_thinking_block_binding_param import BetaThinkingBlockBindingParam

__all__ = ["BetaThinkingConfigAdaptiveParam"]


class BetaThinkingConfigAdaptiveParam(TypedDict, total=False):
    type: Required[Literal["adaptive"]]

    block_binding: Optional[BetaThinkingBlockBindingParam]
    """
    Controls for block binding: what happens when a thinking block this request
    sends back fails the conversation check. `null`, absent or an empty object means
    every default.
    """

    display: Optional[Literal["summarized", "omitted", "updates", "titles"]]
    """Controls how thinking content appears in the response.

    When set to `summarized`, thinking is returned normally. When set to `omitted`,
    thinking content is redacted but a signature is returned for multi-turn
    continuity. The default depends on the model; see
    [Controlling thinking display](https://platform.claude.com/docs/en/build-with-claude/thinking#controlling-thinking-display).
    """
