# Message Helpers

## Streaming Responses

```python
async with client.messages.stream(
    max_tokens=1024,
    messages=[
        {
            "role": "user",
            "content": "Say hello there!",
        }
    ],
    model="claude-sonnet-5-6",
) as stream:
    async for text in stream.text_stream:
        print(text, end="", flush=True)
    print()
```

`client.messages.stream()` returns a `MessageStreamManager`, which is a context manager that yields a `MessageStream` which is iterable, emits events and accumulates messages.

Alternatively, you can use `client.messages.create(..., stream=True)` which returns an
iterable of the events in the stream and uses less memory (most notably, it does not accumulate a final message
object for you).

The stream will be cancelled when the context manager exits but you can also close it prematurely by calling `stream.close()`.

See an example of streaming helpers in action in [`examples/messages_stream.py`](examples/messages_stream.py).

> [!NOTE]
> The synchronous client has the same interface just without `async/await`.

### Lenses

#### `.text_stream`

Provides an iterator over just the text deltas in the stream:

```py
async for text in stream.text_stream:
    print(text, end="", flush=True)
print()
```

### Events

The events listed here are just the event types that the SDK extends, for a full list of the events returned by the API, see [these docs](https://docs.anthropic.com/en/api/messages-streaming#event-types).

```py
from anthropic import AsyncAnthropic

client = AsyncAnthropic()

async with client.messages.stream(
    max_tokens=1024,
    messages=[
        {
            "role": "user",
            "content": "Say hello there!",
        }
    ],
    model="claude-sonnet-5-6",
) as stream:
    async for event in stream:
        if event.type == "text":
            print(event.text, end="", flush=True)
        elif event.type == 'content_block_stop':
            print('\n\ncontent block finished accumulating:', event.content_block)

    print()

# you can still get the accumulated final message outside of
# the context manager, as long as the entire stream was consumed
# inside of the context manager
accumulated = await stream.get_final_message()
print("accumulated message: ", accumulated.to_json())
```

#### `text`

This event is yielded whenever a text `content_block_delta` event is returned by the API & includes the delta and the accumulated snapshot, e.g.

```py
if event.type == "text":
    event.text  # " there"
    event.snapshot  # "Hello, there"
```

#### `input_json`

This event is yielded whenever a JSON `content_block_delta` event is returned by the API & includes the delta and the accumulated snapshot, e.g.

```py
if event.type == "input_json":
    event.partial_json  # ' there"'
    event.snapshot  # '{"message": "Hello, there"'
```

#### `message_stop`

The event is fired when a full Message object has been accumulated.

```py
if event.type == "message_stop":
    event.message  # Message
```

#### `content_block_stop`

The event is fired when a full ContentBlock object has been accumulated.

```py
if event.type == "content_block_stop":
    event.content_block  # ContentBlock
```

With `resumption` enabled and the `resumption-2026-10-08` beta, a response can stop in the middle of a block. In `client.beta.messages.stream()`:

- `event.incomplete` is `True` for the block that was cut off, and `event.content_block` is an `incomplete_*` block, such as `incomplete_tool_use`. The message has it in `incomplete_content`, not `content`.
- When you resume the turn, the response repeats the output of that block. Events for the repeated output have `replayed` set to `True`, and `.text_stream` skips them.

### Methods

#### `await .close()`

Aborts the request.

#### `await .until_done()`

Blocks until the stream has been read to completion.

#### `await .get_final_message()`

Blocks until the stream has been read to completion and returns the accumulated `Message` object.

#### `await .get_final_text()`

> [!NOTE]
> Currently the API will only ever return 1 content block

Blocks until the stream has been read to completion and returns all `text` content blocks concatenated together.

## Message Threads

A message thread (beta) keeps the conversation on the server, so each request sends only the new messages instead of the whole history. `client.beta.messages.thread(...)` takes what `create()` takes and sends nothing until the first turn.

```py
thread = client.beta.messages.thread(
    model="claude-sonnet-5-6",
    max_tokens=1024,
    system="You are a support agent for Acme.",
)

first = thread.send({"role": "user", "content": "My order #4821 hasn't arrived."})
second = thread.send({"role": "user", "content": "It's been two weeks."})
```

`thread.tool_runner()` runs the [tool loop](tools.md#tool-runner) over this thread.

With `resumption` enabled and the `resumption-2026-10-08` beta, a reply can stop before it is complete. To resume it, call `send()` with no messages. If `thread.tool_runner()` stopped there, call it again instead. A runner from `client.beta.messages.tool_runner()` doesn't expose its thread, so it can't be resumed this way.

Objects you pass aren't copied and edits to them can reach later requests, including automatic resumes, so give each user their own thread and objects.

If you use a tool runner or might resume by hand, set credentials and MCP servers on the thread or runner, not per call. With `thread.tool_runner()`, set MCP servers on the thread, and pass its request options again each time you call it. A tool runner sends tool results without an earlier call's arguments. Pass per-call values again after any failed call or a stream that ended early, or when you pass a resumption token or disable `resumption`.

With `resumption` enabled, the arguments of a call whose reply stopped early, credentials included, carry over to the resume unless you pass new ones or replace them with `thread.update()`. Use `thread.update()` with a tool runner too, because `set_messages_params()` doesn't replace them if you edit a value in place or give the thread's own value. The stopped call's `fallback_credit_token` doesn't carry over. New `extra_headers` replace all the earlier ones, `Authorization` included. The API rejects a resume that changes most request fields.

A tool runner that resumes a turn also runs the turn's earlier tool calls, which are not in the message it yields, even after a `break` (unless they were in the `deferred_tool_calls` of an earlier runner on the same thread when you left its loop early). To choose which calls run, finish the turn with `send()` instead, then answer its calls in `thread.messages` yourself.

If `send()` or `stream()` fails and `thread.messages` is longer than before the call, the thread kept your message. Call `send()` with no messages to try again, because sending the message again would repeat it. Otherwise, make the same call again. A retry can resend the whole history, so pass strings and lists, not open files, generators or paths that change.

After an automatic resume fails or you leave its stream, trying again starts the call over, so output is billed again and tools can run again. The thread keeps that call's container, and its `system` and `tools` if it created the thread. If the call started that container, use `thread.update()` before you try again to set `container` to `None`, or to just `{"skills": [...]}` if it has skills. If you gave the thread a resumption token and it didn't keep your message, pass the token again.

See [`examples/message_threads.py`](examples/message_threads.py).

## Resuming a turn automatically

`BetaAutoResumeMiddleware` finishes turns that stop early, so that one call returns the whole turn. When a response stops at `max_tokens`, the server timeout or `pause_turn`, the middleware sends another request that continues where the response stopped.

```py
from anthropic import Anthropic, BetaAutoResumeMiddleware

client = Anthropic(middleware=[BetaAutoResumeMiddleware(max_resumes=3)])
```

- `max_resumes` is the most times to resume one turn. `should_resume` is a function that decides each time, and can be async with an async client. Pass one or both. A turn that reaches the limit is returned as it is.
- To use other limits for one call, add another `BetaAutoResumeMiddleware` with `client.with_middleware()`. The last one added applies.
- To turn it off for one call, pass `resumption={"type": "disabled"}`.
- The API cannot resume most requests that have a small `max_tokens`, `stop_sequences`, an output format or a strict tool.
- `max_tokens` and `timeout` apply to each request, not to the whole turn.
- `usage` is the total of the turn. If more than one model served the turn, `usage` covers only the last one, and `usage.iterations` covers them all.
- If a request that resumes the turn fails, the call raises its error.
- If a block was cut off and the turn was not resumed, the block is in `incomplete_content`, not `content`.
- With `parse()` or `stream()`, `parsed_output` is `None` for an answer that is still cut off, unless a complete text block came before it.
- A [thread](#message-threads) resumes its turns within the same limits.
- Add it to `middleware` or `with_middleware()` directly. If you wrap it in another middleware, threads do not resume and tool runners ignore its limits.
- It does not apply to requests that set `thread` themselves, to `count_tokens()` or to batches. If one of these needs the `resumption-2026-10-08` beta, pass it in `betas`.
- It cannot be combined with `BetaRefusalFallbackMiddleware`. To handle refusals, use the `fallbacks` request param, where it is available. Fallbacks are not tried once a turn resumes. With auto-resume on, a fallback model starts the text again instead of continuing it, so text before a `fallback` block can be repeated after it. To avoid showing it twice, clear the reply's displayed text since the last tool result when that block arrives, and send the history back unchanged. `text_stream` does not include the block, so read the stream's events instead.

## MCP Helpers

This SDK provides helpers for integrating with [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) servers. These helpers convert MCP types to Anthropic API types, reducing boilerplate when working with MCP tools, prompts, and resources.

> **Note:** The Claude API also supports an [`mcp_servers` parameter](https://docs.anthropic.com/en/docs/agents-and-tools/mcp) that lets Claude connect directly to remote MCP servers.
>
> - Use `mcp_servers` when you have remote servers accessible via URL and only need tool support.
> - Use the MCP helpers when you need local MCP servers, prompts, resources, or more control over the MCP connection.

> **Requires:** `pip install anthropic[mcp]` (Python 3.10+)

### Using MCP tools with tool_runner

```py
from anthropic import AsyncAnthropic
from anthropic.lib.tools.mcp import async_mcp_tool
from mcp import ClientSession
from mcp.client.stdio import stdio_client, StdioServerParameters

client = AsyncAnthropic()

async with stdio_client(StdioServerParameters(command="mcp-server")) as (read, write):
    async with ClientSession(read, write) as mcp_client:
        await mcp_client.initialize()

        tools_result = await mcp_client.list_tools()
        runner = client.beta.messages.tool_runner(
            model="claude-sonnet-5-6",
            max_tokens=1024,
            messages=[{"role": "user", "content": "Use the available tools"}],
            tools=[async_mcp_tool(t, mcp_client) for t in tools_result.tools],
        )
        async for message in runner:
            print(message)
```

> [!TIP]
> `mcp_tool` is the sync counterpart of `async_mcp_tool`. Because an MCP `ClientSession` must be driven by the
> event loop that owns it, the tools it returns can only be called from an AnyIO worker thread — drive the sync
> `tool_runner()` from inside `anyio.to_thread.run_sync()` so that it can call back into that loop.

### Using MCP prompts

```py
from anthropic.lib.tools.mcp import mcp_message

prompt = await mcp_client.get_prompt(name="my-prompt")
response = await client.beta.messages.create(
    model="claude-sonnet-5-6",
    max_tokens=1024,
    messages=[mcp_message(m) for m in prompt.messages],
)
```

### Using MCP resources as content

```py
from anthropic.lib.tools.mcp import mcp_resource_to_content

resource = await mcp_client.read_resource(uri="file:///path/to/doc.txt")
response = await client.beta.messages.create(
    model="claude-sonnet-5-6",
    max_tokens=1024,
    messages=[{
        "role": "user",
        "content": [
            mcp_resource_to_content(resource),
            {"type": "text", "text": "Summarize this document"},
        ],
    }],
)
```

### Uploading MCP resources as files

```py
from anthropic.lib.tools.mcp import mcp_resource_to_file

resource = await mcp_client.read_resource(uri="file:///path/to/data.json")
uploaded = await client.files.upload(file=mcp_resource_to_file(resource))
```

### Error handling

The conversion functions raise `UnsupportedMCPValueError` if an MCP value cannot be converted to a format supported by the Claude API (e.g., unsupported content type like audio, unsupported MIME type).

# Self-Hosted Environment Runner

For running a managed agent's tools locally against a self-hosted environment, the SDK exposes three pieces:

- `client.beta.environments.work.worker(...)` — the full worker (an `EnvironmentWorker`): polls the
  environment for work and, for each session, sets up the workdir and skills, runs your tools, and keeps
  the work item alive until the session is done. `worker.handle_item(...)` does the same for one item
  you've already claimed. Async only.
- `client.beta.sessions.events.tool_runner(...)` — runs the matching tool for each call the session is
  waiting on, posts the result, and yields a `DispatchedToolCall`. Use it directly to observe each call.
  Async only. It sends no heartbeats for the work item; the worker does.
- `client.beta.environments.work.poller(...)` — polling only: claims work items and yields each one.
  Async only.

The standard `agent_toolset_20260401` implementations (`bash`, `read`, `write`, `edit`, `glob`,
`grep`) plus the workdir/skills `AgentToolContext` live in `anthropic.lib.tools.agent_toolset`.

The high-level worker is one object:

```python
import os
from anthropic import AsyncAnthropic
from anthropic.lib.tools import beta_async_tool
from anthropic.lib.tools.agent_toolset import beta_agent_toolset_20260401

client = AsyncAnthropic()


@beta_async_tool
async def deploy(target: str) -> str:
    ...


await client.beta.environments.work.worker(
    environment_id=os.environ["ANTHROPIC_ENVIRONMENT_ID"],
    environment_key=os.environ["ANTHROPIC_ENVIRONMENT_KEY"],
    workdir="/workspace",
    # A list, or a function of each session's `AgentToolContext`. Defaults to `beta_agent_toolset_20260401(env)`.
    tools=lambda env: [*beta_agent_toolset_20260401(env), deploy],
).run()  # loops until the task is cancelled
```

If you already hold a claimed work item — e.g. an `ant beta:worker poll --on-work` script handed one to a
fresh process — call `handle_item`. With no arguments it reads `ANTHROPIC_WORK_ID`,
`ANTHROPIC_ENVIRONMENT_ID`, `ANTHROPIC_SESSION_ID` and `ANTHROPIC_ENVIRONMENT_KEY`, which that command sets:

```python
await client.beta.environments.work.worker(workdir="/workspace", tools=tools).handle_item()
```

Pass the values explicitly when you have the objects in hand (e.g. you iterate the poller yourself, with
`auto_stop=False` because `handle_item` stops the item):

```python
await client.beta.environments.work.worker(workdir="/workspace", tools=tools).handle_item(
    work_id=work.id,
    environment_id=work.environment_id,
    session_id=work.data.id,
    environment_key=environment_key,
    work_secret=work.secret,
)
```

If you want to observe each tool call (or wire up the workdir / poller yourself), use the
session tool runner directly:

```python
from anthropic import AsyncAnthropic
from anthropic.lib.tools.agent_toolset import AgentToolContext, beta_agent_toolset_20260401

client = AsyncAnthropic()

async for work in client.beta.environments.work.poller(
    environment_id=..., environment_key=environment_key,
):
    if work.data.type != "session":
        continue
    # With `client` and `session`, `AgentToolContext` downloads the skills into `{workdir}/skills/`.
    session = await client.beta.sessions.retrieve(work.data.id)
    async with AgentToolContext(workdir="/workspace", client=client, session=session) as env:
        async for call in client.beta.sessions.events.tool_runner(
            work.data.id,
            tools=beta_agent_toolset_20260401(env),
            environment_key=environment_key,
        ):
            print(f"{call.name} -> {'error' if call.is_error else 'ok'}")
```

`beta_agent_toolset_20260401(env)` returns a plain `list[BetaAsyncFunctionTool]`. Filter or extend
it directly:

```python
from anthropic.lib.tools import beta_async_tool
from anthropic.lib.tools.agent_toolset import beta_read_tool, beta_agent_toolset_20260401

tools = [*beta_agent_toolset_20260401(env), deploy]
tools = [t for t in beta_agent_toolset_20260401(env) if t.name != "bash"]
```

> **Don't pass `bash` to the Messages tool runner.** `client.beta.messages.tool_runner(...)` does not
> call a tool's `close`, so it leaks a shell per run. Use the session tool runner or the worker, or drop
> `bash` as above.

> **Calls run one at a time by default.** Pass a higher `max_concurrent_calls` (`None` for no limit) to
> run the calls of different session threads concurrently. Your tools must then be safe to call
> concurrently.

> **Writing tools.** Keep async tools non-blocking: run blocking work with `anyio.to_thread.run_sync`,
> or write a sync tool (`@beta_tool`), which calls async code with `anyio.from_thread.run`. An interrupt
> or the 325 s limit can cancel a call, so shield what an async tool awaits to clean up.

The `bash` tool runs unrestricted commands on the host, so run the worker inside a container or other
isolation boundary you control. The file tools are confined to the workdir. `bash` does not inherit the
runner's `ANTHROPIC_*` variables; pass `AgentToolContext(env=...)` to set its environment.

See [`examples/managed-agents-self-hosted-sandbox-worker.py`](examples/managed-agents-self-hosted-sandbox-worker.py) for a complete example.
