from __future__ import annotations

from anthropic import Anthropic
from anthropic.types import ToolParam, MessageParam, ToolResultBlockParam

client = Anthropic()

user_message: MessageParam = {
    "role": "user",
    "content": "What is the weather in SF?",
}
tools: list[ToolParam] = [
    {
        "name": "get_weather",
        "description": "Get the weather for a specific location",
        "input_schema": {
            "type": "object",
            "properties": {"location": {"type": "string"}},
        },
    }
]

message = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=1024,
    messages=[user_message],
    tools=tools,
)
print(f"Initial response: {message.model_dump_json(indent=2)}")

tool_results: list[ToolResultBlockParam] = []
for block in message.content:
    if block.type != "tool_use":
        continue

    result: ToolResultBlockParam = {"type": "tool_result", "tool_use_id": block.id}
    if block.name == "get_weather":
        result["content"] = "The weather is 73f"
    else:
        result["content"] = f"Unsupported tool: {block.name}"
        result["is_error"] = True
    tool_results.append(result)

if tool_results:
    response = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=1024,
        messages=[
            user_message,
            {"role": message.role, "content": message.content},
            {"role": "user", "content": tool_results},
        ],
        tools=tools,
    )
    print(f"\nFollow-up response: {response.model_dump_json(indent=2)}")
