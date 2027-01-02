from typing import Optional
from typing_extensions import Literal

from ..._models import BaseModel
from .beta_cache_control_ephemeral import BetaCacheControlEphemeral

__all__ = ["BetaWaitTool20261101"]


class BetaWaitTool20261101(BaseModel):
    """
    The tool that the model calls when it has nothing to do until a running
    tool call has a result.

    Declare it from the first request of a conversation, so that `tools` does not
    change midway. A request must declare it once `messages` holds a `tool_result`
    whose `status` is `running`, or a later result for the same call.

    The API does not wait. After a `wait` call, send your next request when a
    result is ready, or when any `timeout_seconds` in the `wait` call's input or
    your `max_wait_seconds` has passed. In that request, answer the `wait` call
    with a `tool_result` of its own, and send each ready result as a `tool_result`
    with the `tool_use_id` of the call that it belongs to.
    """

    name: Literal["wait"]
    """Name of the tool.

    This is how the tool will be called by the model and in `tool_use` blocks.
    """

    type: Literal["wait_20261101"]

    cache_control: Optional[BetaCacheControlEphemeral] = None
    """Create a cache control breakpoint at this content block."""

    max_wait_seconds: Optional[int] = None
    """The longest that one wait may last, in seconds.

    The model is told this limit. The API does not enforce it, so your code must end
    the wait.
    """
