fix(environments): claim a work item before serving it and do not stop items whose lease was lost

- The poller's `auto_stop` now sends a force stop.
- `handle_item()` logs a failure instead of raising it if the lease was lost. It raises errors as they are, not in an `ExceptionGroup`.
- Memory files are also uploaded when the session goes idle, and the skills of subagents are downloaded too. Of two skills with one name, the first is kept (was the last).
