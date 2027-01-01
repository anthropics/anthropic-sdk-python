fix(tools): preserve toolset order when streamed tool calls overlap

With `run_tools_eagerly=True`, the sync and async tool runners now run overlapping calls to the same toolset in model order and list deferred calls in that order.
