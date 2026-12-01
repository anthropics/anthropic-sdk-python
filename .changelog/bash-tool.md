fix(tools): kill what the `bash` tool's shell started, and save long output to a file

- A timeout or a cancellation kills the shell and its background jobs. Once a shell has ended, `bash` refuses calls until one passes `restart`.
- A command may run for 295 seconds (was 120). Output is stdout and then stderr (stderr first for a failed command), cut after 30,000 characters (was the last 100 KiB), with the path of a file that has the rest.
- `read` asks for a `view_range` above 110,000 bytes (was 256 KiB).
- Use `BashSession.start()`, because `BashSession()` takes other arguments.
