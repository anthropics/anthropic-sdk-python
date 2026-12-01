fix(tools): run only the session tool calls that the session is waiting on

- A running async tool is cancelled when the session no longer accepts its result or the runner stops. The tool timeout is 325 seconds (was 150).
- `bash` keeps one shell for each session thread.
- A permanent API error from reading the session, such as the 404 for a deleted session, is raised.
- Async tools must shield what they await to clean up (`anyio.CancelScope(shield=True)`), and run blocking work with `anyio.to_thread.run_sync`, which is awaited on a cancel.
