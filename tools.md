# Tools helpers

To define a tool, you can use the `@beta_tool` decorator on any python function like so:

```python
from anthropic import beta_tool

@beta_tool
def sum(left: int, right: int) -> str:
    """Adds two integers together.
    Args:
        left (int): The first integer to add.
        right (int): The second integer to add.
    Returns:
        int: The sum of left and right integers.
    """

    return str(left + right)
```

> [!TIP]
> If you're using the async client, replace `@beta_tool` with `@beta_async_tool` and define the function with `async def`.

The `@beta_tool` decorator will inspect the function arguments and the docstring to extract a json schema representation of the given function, in this case it'll be turned into:

```json
{
  "name": "sum",
  "description": "Adds two integers together.",
  "input_schema": {
    "additionalProperties": false,
    "properties": {
      "left": {
        "description": "The first integer to add.",
        "title": "Left",
        "type": "integer"
      },
      "right": {
        "description": "The second integer to add.",
        "title": "Right",
        "type": "integer"
      }
    },
    "required": ["left", "right"],
    "type": "object"
  }
}
```

If you want to implement calling the tool yourself, you can then pass the to the API like so:

```python
message = client.beta.messages.create(
    tools=[get_weather],
    # ...
    max_tokens=1024,
    model="claude-sonnet-5-6",
    messages=[{"role": "user", "content": "What is 2 + 2?"}],
)
```

or you can use our [tool runner](#tool-runner)!

## Tool runner

We provide a `client.beta.messages.tool_runner()` method that can automatically call tools defined with `@beta_tool()`. This method returns a `BetaToolRunner` class that is an iterator where each iteration yields a new `BetaMessage` instance from an API call. Iteration is driven by each message's `stop_reason`: on `tool_use` the runner executes the requested tools and sends the results back, on `pause_turn` or `compaction` it sends the turn back unchanged so the server can resume it, and on any other stop reason it stops after yielding that final message without running tools. With `resumption` enabled (beta), it sends the token of a `pause_turn`, or disables `resumption` if there is none. With the `resumption-2026-10-08` beta, it does not run the calls before a `fallback` block. With [`BetaAutoResumeMiddleware`](helpers.md#resuming-a-turn-automatically) on the client, it also stops at a `pause_turn` that reached the middleware's limits.

```py
runner = client.beta.messages.tool_runner(
    max_tokens=1024,
    model="claude-sonnet-5-6",
    tools=[sum],
    messages=[{"role": "user", "content": "What is 9 + 10?"}],
)
for message in runner:
    rich.print(message)
```

Leaving the loop early does not end the runner: `runner.until_done()` resumes it and returns the final message. To stop a runner you will not resume, call `runner.close()` (`await runner.close()` for the async runner), which also ends its OpenTelemetry span.

The tool runner keeps its conversation in a [message thread](helpers.md#message-threads) by default; pass `thread=False` to send the whole history with every request. `system` and `tools` cannot change during a run unless the runner was created with `thread=False`.

### Running tools while the reply streams

By default, the runner runs a reply's tools after your loop body for that reply ends. With `run_tools_eagerly=True` and `stream=True`, each tool runs as soon as the model finishes writing its call. To hold a call until your loop body ends, pass it to `runner.defer_tool_call()` when you see it. It won't have run yet. `runner.deferred_tool_calls` lists the held calls, so read it after the stream ends.

```py
runner = client.beta.messages.tool_runner(
    max_tokens=1024,
    model="claude-sonnet-5-6",
    tools=[list_files, delete_file],
    messages=[{"role": "user", "content": "Clean up the log files in /tmp/demo."}],
    stream=True,
    run_tools_eagerly=True,
)
for stream in runner:
    for event in stream:
        if event.type == "content_block_start" and event.content_block.type == "tool_use":
            if event.content_block.name == "delete_file":
                runner.defer_tool_call(event.content_block)

    held = runner.deferred_tool_calls
    if held and not confirm(held):
        break
```

Here, `break` means the held call never runs. A call that ran while the reply streamed can't be taken back: if the reply is then cut short, or you replace the history, the model never gets its result and may ask for the same call again. So defer calls that aren't safe to run twice. See [`examples/tools_runner_deferred_streaming.py`](examples/tools_runner_deferred_streaming.py).

The calls run one at a time, in the order the model has moved on from them, and reading the stream waits while one runs. When a `resumption` token continues a turn that has calls waiting, those calls are held, and no call of the reply runs until your loop body ends. They then run, even if an earlier runner already ran them. A call that was held when you left the loop early gets an error result instead only from a new runner on the same thread. `until_done()` or a runner you give the token runs it. If the reply stopped at `max_tokens` or `server_timeout`, `until_done()` only stops holding the call, and the next runner on the thread runs it.

A toolset call, such as a browser or computer action, runs while the reply streams too, and its toolset's `confirm` is still asked before it runs. Once a toolset's call is held, that toolset's later calls in the reply wait with it until your loop body ends. Once one fails, they are not run at all.

### Compacting the conversation

With the `compact-2026-09-04` beta you decide when a conversation is compacted: a request with the `compaction` param returns a single `compaction` block, which then replaces the messages it summarizes. In a tool runner, call `runner.compact_before_next_turn()` and the runner does this for you.

```py
runner = client.beta.messages.tool_runner(
    max_tokens=1024,
    model="claude-sonnet-5-6",
    betas=["compact-2026-09-04"],
    tools=[search_docs],
    messages=[{"role": "user", "content": "Find every page that mentions rate limits."}],
)
for message in runner:
    if message.usage.input_tokens > 100_000:
        runner.compact_before_next_turn()
```

The call only schedules the compaction. Once the current turn has finished, including any tool calls, the runner requests a summary, replaces its message history with the compaction response the API returns, and carries on. If the current turn is the last one, the runner compacts and then stops. If you call it before iterating, the compaction is the first request. A turn that was paused (`pause_turn`) is resumed and finished first.

The compaction response is yielded like any other message and doesn't count towards `max_iterations`. It has `stop_reason == "compaction"`, the summary is in `message.content[0].content`, and its top-level `usage.input_tokens` and `usage.output_tokens` are 0: what the compaction cost is in `usage.iterations`. Calling `compact_before_next_turn()` while handling that message does nothing, so a threshold like the one above doesn't compact twice.

`compact_before_next_turn()` takes the same config as the `compaction` param of `messages.create()`, for example to give your own summarization instructions:

```py
runner.compact_before_next_turn({"type": "summarize", "instructions": "Keep the page URLs found so far."})
```

A few things to know:

- Calling it again before the compaction runs replaces the pending one.
- The runner doesn't add the beta for you, so pass `betas=["compact-2026-09-04"]`.
- `context_management`, `stop_sequences`, a `tool_choice` that forces a tool (`any` or `tool`) and the output format (`output_format` or `output_config["format"]`, including the one in each of the `fallbacks`) are left out of the compaction request, because the API doesn't accept them together with `compaction`, and are sent again afterwards. `compact_before_next_turn()` raises if `context_management` has a `compact_*` edit.
- While you're handling the compaction response, `append_messages()` and replacing `messages` with `set_messages_params()` raise, because the compaction response is about to replace the messages. Other params can still be changed.
- If the API returns no summary, the runner logs a warning and keeps the history as it is.
- If the run ends on a turn that was cut short with tool calls whose results were never sent (`stop_reason == "max_tokens"`, for example), the pending compaction is skipped with a warning. With the resumption beta, the same goes for a turn whose last complete block is thinking or a server tool's call or result. It is also skipped if the run stops at `max_iterations` or you `break` out of the loop.
- The `compaction` param itself can't be set on a tool runner, because every request in the loop would compact again.

### Adding and removing tools during a run

Changing the `tools` param in the middle of a conversation misses the prompt cache for everything sent so far. With the `inline-tools-2026-09-15` beta a tool change is sent as a message instead, and `runner.add_tools()` and `runner.remove_tools()` do that for you. `tools` is sent exactly as you first passed it on every request.

```py
runner = client.beta.messages.tool_runner(
    max_tokens=1024,
    model="claude-sonnet-5-6",
    betas=["inline-tools-2026-09-15"],
    tools=[get_time],
    messages=[{"role": "user", "content": "Find a slot for a 30 minute call with Sam next week."}],
)
for message in runner:
    if calendar.just_connected():
        runner.add_tools(find_free_slots)
    if calendar.just_disconnected():
        runner.remove_tools(find_free_slots)  # or by name: "find_free_slots"
```

`add_tools()` takes function tools and raw tool definitions, as `tool_runner(tools=...)` does, but not a runnable toolset, a raw definition of a toolset the runner has, or a tool named like one of its toolsets. The whole definition is sent to the model either way.

- A function tool can be called from the request that carries its definition. If a tool of the same name is already there, the new function replaces it straight away: a call the model has already made in the message you're handling runs the new one.
- Raw definitions are for server tools, such as `{"type": "web_search_20250305", "name": "web_search"}`, which the API runs. The tool runner never runs one: a call to it gets a "not found" error result and a warning, and it stops running a function tool of the same name straight away.
- An `mcp_toolset` definition also needs its server in `mcp_servers`, which `add_tools()` doesn't change.

`remove_tools()` takes the tools themselves or their names.

- The tool stops being run straight away: a call the model already made in the message you're handling gets the same "not found" error result as a call to an unknown tool. To bring it back, pass it to `add_tools()` again.
- Removing a server tool only tells the model.

A few things to know:

- Changes made while you're handling a message are sent together as one `role: "system"` message, in the order you made them, right after that turn's tool results. Changes made before iterating follow the initial messages.
- After a paused turn (`pause_turn`) the turn is sent back as it came, and the changes go out with the request after that.
- Changes still waiting when the run ends are never sent.
- The runner doesn't add the beta for you, so pass `betas=["inline-tools-2026-09-15"]`.
- Changing `tools` with `set_messages_params()` misses the prompt cache and gives the runner no new function tool to run: a call to a tool added this way, or taken out of `tools` this way, is answered "not found", and a tool given back as its definition still runs. Unless the runner was created with `thread=False`, the definitions sent cannot change during a run and the runner raises `AnthropicError`, so use `add_tools()` and `remove_tools()`.
- Use either these methods or `tool_addition` / `tool_removal` blocks you append yourself for a given tool, not both.
- In the rare case where a compaction response comes back without `tool_changes` even though the messages it summarized added or removed tools, the model goes back to the tools in `tools`, and the tool runner doesn't detect it. Call `add_tools()` / `remove_tools()` again after that compaction if you need the change restored.
- Runnable toolsets, such as a browser or computer toolset, can't be added or removed this way: a runner keeps the ones it was created with.

## Browser toolset

The browser toolset has its own guide, [browser-toolset.md](browser-toolset.md): subclassing `BetaAbstractBrowserToolset20260801` (or its async twin) to drive a real browser, its options, policies and result types, and how to run one safely.

## Computer toolset

The computer toolset has its own guide, [computer-toolset.md](computer-toolset.md): subclassing `BetaAbstractComputerToolset20260801` (or its async twin) to drive a desktop, its options and result types, coordinate scaling, the image-size limit, and how to run one safely.

## ToolError

To report an error from a tool back to the model, raise a `ToolError`. Unlike a plain exception, `ToolError` accepts content blocks, allowing you to include images or other structured content in the error response:

```py
from anthropic import beta_tool
from anthropic.lib.tools import ToolError

@beta_tool
def take_screenshot(url: str) -> str:
    """Take a screenshot of a URL."""
    if not is_valid_url(url):
        raise ToolError(f"Invalid URL: {url}")
    result = capture(url)
    if result.error:
        # Include the error screenshot so the model can see what went wrong
        raise ToolError([
            {"type": "text", "text": f"Failed to load page: {result.error}"},
            {"type": "image", "source": {"type": "base64", "data": result.screenshot, "media_type": "image/png"}},
        ])
    return result.data
```

If a plain exception is raised, its `repr()` will be sent to the model as a text error and logged. `ToolError` is not logged since it represents an intentional error response. From a browser or computer toolset, only a `ToolError`'s text blocks are sent.
