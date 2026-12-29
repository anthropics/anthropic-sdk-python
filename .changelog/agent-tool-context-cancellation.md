fix(tools): remove downloaded skills when an AgentToolContext is cancelled

When an AnyIO cancellation interrupts an `async with AgentToolContext(...)` block, the context now removes its downloaded skill directories before cancellation propagates.
