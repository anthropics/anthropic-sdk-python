fix(tools): reopen async context manager tools on the next session runner iteration

When you call `SessionToolRunner.until_done()` again after an idle timeout, a `beta_async_tool` defined with `@asynccontextmanager` now enters a fresh context on its first call. Previously, the tool could try to use a file or connection closed at the end of the previous iteration.
