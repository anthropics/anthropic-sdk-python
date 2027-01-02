from typing import Optional
from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaThinkingDelta"]


class BetaThinkingDelta(BaseModel):
    estimated_tokens: Optional[int] = None
    """
    Estimated number of thinking tokens generated since the previous count in this
    response. Sum the values across the response's `thinking_delta` events for a
    progress indicator. Present whenever the `thinking-token-count-2026-05-13` beta
    is set; `null` unless thinking text is being withheld (for example, when
    `thinking.display` is `"omitted"`) and a count is due. Each count is a
    non-negative multiple of a fixed quantum and the cadence is rate-limited, so
    this is a deliberately lossy display hint, not a billable count;
    `usage.output_tokens` remains authoritative.
    """

    thinking: str
    """The incremental `thinking` text for this content block.

    Concatenate the `thinking` values of successive `thinking_delta` events to
    assemble the block's full `thinking` value.
    """

    type: Literal["thinking_delta"]
