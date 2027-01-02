from __future__ import annotations

from typing import Optional
from typing_extensions import Literal, Required, TypedDict

from .beta_cache_control_ephemeral_param import BetaCacheControlEphemeralParam

__all__ = ["BetaWaitTool20261101Param"]


class BetaWaitTool20261101Param(TypedDict, total=False):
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

    name: Required[Literal["wait"]]
    """Name of the tool.

    This is how the tool will be called by the model and in `tool_use` blocks.
    """

    type: Required[Literal["wait_20261101"]]

    cache_control: Optional[BetaCacheControlEphemeralParam]
    """Create a cache control breakpoint at this content block."""

    max_wait_seconds: int
    """The longest that one wait may last, in seconds.

    The model is told this limit. The API does not enforce it, so your code must end
    the wait.
    """
