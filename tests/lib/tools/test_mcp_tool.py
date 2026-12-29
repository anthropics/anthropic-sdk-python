# pyright: reportUnknownArgumentType=false, reportUnknownMemberType=false, reportUnknownVariableType=false, reportMissingImports=false, reportUnknownParameterType=false
from __future__ import annotations

import json
import base64
from typing import Any

import anyio
import httpx2
import pytest
from anyio.to_thread import run_sync

mcp = pytest.importorskip("mcp")

from mcp.types import (  # noqa: E402
    Tool,
    TextContent,
    AudioContent,
    ImageContent,
    ResourceLink,
    PromptMessage,
    CallToolResult,
    EmbeddedResource,
    ReadResourceResult,
    BlobResourceContents,
    TextResourceContents,
)

from anthropic import Anthropic, AsyncAnthropic
from anthropic.lib.tools import ToolError
from anthropic.lib.tools.mcp import (
    UnsupportedMCPValueError,
    mcp_tool,
    mcp_content,
    mcp_message,
    async_mcp_tool,
    mcp_resource_to_file,
    mcp_resource_to_content,
)

# -----------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------


def _text_resource(uri: str = "file:///x.txt", text: str = "hello", mime: str | None = None) -> TextResourceContents:
    return TextResourceContents.model_validate({"uri": uri, "text": text, **({"mimeType": mime} if mime else {})})


def _blob_resource(uri: str = "file:///x.bin", blob: str = "", mime: str | None = None) -> BlobResourceContents:
    return BlobResourceContents.model_validate({"uri": uri, "blob": blob, **({"mimeType": mime} if mime else {})})


def _read_result(contents: list[Any]) -> ReadResourceResult:
    return ReadResourceResult.model_validate({"contents": contents})


class FakeClientSession:
    """Quacks like the `call_tool` part of `mcp.ClientSession`, recording each call."""

    def __init__(self, result: CallToolResult | None = None) -> None:
        self.result = result or CallToolResult(content=[TextContent(type="text", text="tool output")], isError=False)
        self.calls: list[dict[str, Any]] = []

    async def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> CallToolResult:
        self.calls.append({"name": name, "arguments": arguments})
        return self.result


def _mock_client(result: CallToolResult | None = None) -> Any:
    return FakeClientSession(result)


# -----------------------------------------------------------------------
# Tests: mcp_content
# -----------------------------------------------------------------------


class TestMCPContent:
    def test_text_content(self) -> None:
        result = mcp_content(TextContent(type="text", text="hello world"))
        assert result["type"] == "text"
        assert result["text"] == "hello world"

    def test_text_content_with_cache_control(self) -> None:
        result = mcp_content(TextContent(type="text", text="hi"), cache_control={"type": "ephemeral"})
        assert not isinstance(result, str)
        assert result["type"] == "text"
        assert "cache_control" in result
        assert result["cache_control"] == {"type": "ephemeral"}

    def test_image_content_png(self) -> None:
        result = mcp_content(ImageContent(type="image", data="abc123", mimeType="image/png"))
        assert result["type"] == "image"
        source = result["source"]
        assert source["type"] == "base64"
        assert source["data"] == "abc123"
        assert source["media_type"] == "image/png"

    def test_image_content_jpeg(self) -> None:
        result = mcp_content(ImageContent(type="image", data="abc", mimeType="image/jpeg"))
        assert not isinstance(result, str)
        assert result["type"] == "image"
        assert "media_type" in result["source"]
        assert result["source"]["media_type"] == "image/jpeg"

    def test_image_content_gif(self) -> None:
        result = mcp_content(ImageContent(type="image", data="abc", mimeType="image/gif"))
        assert result["type"] == "image"

    def test_image_content_webp(self) -> None:
        result = mcp_content(ImageContent(type="image", data="abc", mimeType="image/webp"))
        assert result["type"] == "image"

    def test_image_unsupported_mime_type(self) -> None:
        with pytest.raises(UnsupportedMCPValueError, match="image/bmp"):
            mcp_content(ImageContent(type="image", data="abc", mimeType="image/bmp"))

    def test_embedded_resource_text(self) -> None:
        resource = _text_resource(text="doc content", mime="text/plain")
        result = mcp_content(EmbeddedResource(type="resource", resource=resource))
        assert result["type"] == "document"
        assert result["source"]["type"] == "text"
        assert result["source"]["data"] == "doc content"

    def test_embedded_resource_pdf(self) -> None:
        pdf_data = base64.b64encode(b"pdf bytes").decode()
        resource = _blob_resource(uri="file:///doc.pdf", blob=pdf_data, mime="application/pdf")
        result = mcp_content(EmbeddedResource(type="resource", resource=resource))
        assert result["type"] == "document"
        assert result["source"]["type"] == "base64"
        assert result["source"]["media_type"] == "application/pdf"

    def test_embedded_resource_image(self) -> None:
        resource = _blob_resource(uri="file:///img.png", blob="aW1nZGF0YQ==", mime="image/png")
        result = mcp_content(EmbeddedResource(type="resource", resource=resource))
        assert result["type"] == "image"
        assert "media_type" in result["source"]
        assert result["source"]["media_type"] == "image/png"

    def test_audio_unsupported(self) -> None:
        with pytest.raises(UnsupportedMCPValueError, match="audio"):
            mcp_content(AudioContent(type="audio", data="base64data", mimeType="audio/mpeg"))

    def test_resource_link_unsupported(self) -> None:
        with pytest.raises(UnsupportedMCPValueError, match="resource_link"):
            mcp_content(
                ResourceLink.model_validate({"type": "resource_link", "uri": "https://example.com", "name": "x"})
            )

    def test_embedded_resource_no_mime_defaults_to_text(self) -> None:
        resource = _text_resource(text="content")
        result = mcp_content(EmbeddedResource(type="resource", resource=resource))
        assert result["type"] == "document"
        assert result["source"]["type"] == "text"
        assert result["source"]["data"] == "content"

    def test_embedded_resource_unsupported_mime(self) -> None:
        resource = _blob_resource(blob="data", mime="application/octet-stream")
        with pytest.raises(UnsupportedMCPValueError, match="application/octet-stream"):
            mcp_content(EmbeddedResource(type="resource", resource=resource))

    def test_embedded_resource_image_requires_blob(self) -> None:
        resource = _text_resource(text="not blob", mime="image/png")
        with pytest.raises(UnsupportedMCPValueError, match="blob data"):
            mcp_content(EmbeddedResource(type="resource", resource=resource))

    def test_embedded_resource_pdf_requires_blob(self) -> None:
        resource = _text_resource(text="not blob", mime="application/pdf")
        with pytest.raises(UnsupportedMCPValueError, match="blob data"):
            mcp_content(EmbeddedResource(type="resource", resource=resource))


# -----------------------------------------------------------------------
# Tests: mcp_message
# -----------------------------------------------------------------------


class TestMCPMessage:
    def test_user_message(self) -> None:
        msg = PromptMessage(role="user", content=TextContent(type="text", text="hello"))
        result = mcp_message(msg)
        assert result["role"] == "user"
        content_list = result["content"]
        assert len(content_list) == 1
        block: Any = content_list[0]
        assert block["type"] == "text"
        assert block["text"] == "hello"

    def test_assistant_message(self) -> None:
        msg = PromptMessage(role="assistant", content=TextContent(type="text", text="hi there"))
        result = mcp_message(msg)
        assert result["role"] == "assistant"

    def test_message_with_cache_control(self) -> None:
        msg = PromptMessage(role="user", content=TextContent(type="text", text="hi"))
        result = mcp_message(msg, cache_control={"type": "ephemeral"})
        block = result["content"][0]
        assert block["cache_control"] == {"type": "ephemeral"}

    def test_list_comprehension(self) -> None:
        msgs = [
            PromptMessage(role="user", content=TextContent(type="text", text="q1")),
            PromptMessage(role="assistant", content=TextContent(type="text", text="a1")),
        ]
        result = [mcp_message(m) for m in msgs]
        assert len(result) == 2
        assert result[0]["role"] == "user"
        assert result[1]["role"] == "assistant"


# -----------------------------------------------------------------------
# Tests: mcp_resource_to_content
# -----------------------------------------------------------------------


class TestMCPResourceToContent:
    def test_text_resource(self) -> None:
        result = mcp_resource_to_content(_read_result([_text_resource(text="hello", mime="text/plain").model_dump()]))
        assert result["type"] == "document"
        assert "data" in result["source"]
        assert result["source"]["data"] == "hello"

    def test_pdf_resource(self) -> None:
        pdf_data = base64.b64encode(b"pdf content").decode()
        result = mcp_resource_to_content(
            _read_result([_blob_resource(blob=pdf_data, mime="application/pdf").model_dump()])
        )
        assert result["type"] == "document"
        assert "media_type" in result["source"]
        assert result["source"]["media_type"] == "application/pdf"

    def test_image_resource(self) -> None:
        result = mcp_resource_to_content(_read_result([_blob_resource(blob="aW1n", mime="image/png").model_dump()]))
        assert result["type"] == "image"

    def test_empty_contents_raises(self) -> None:
        with pytest.raises(UnsupportedMCPValueError, match="at least one item"):
            mcp_resource_to_content(ReadResourceResult(contents=[]))

    def test_no_supported_mime_raises(self) -> None:
        with pytest.raises(UnsupportedMCPValueError, match="No supported MIME type"):
            mcp_resource_to_content(
                _read_result([_blob_resource(blob="", mime="application/octet-stream").model_dump()])
            )

    def test_selects_first_supported(self) -> None:
        result = mcp_resource_to_content(
            _read_result(
                [
                    _blob_resource(blob="", mime="application/octet-stream").model_dump(),
                    _text_resource(text="found it", mime="text/plain").model_dump(),
                ]
            )
        )
        assert result["type"] == "document"
        assert "data" in result["source"]
        assert result["source"]["data"] == "found it"


# -----------------------------------------------------------------------
# Tests: mcp_resource_to_file
# -----------------------------------------------------------------------


class TestMCPResourceToFile:
    def test_text_resource(self) -> None:
        name, data, _ = mcp_resource_to_file(
            _read_result([_text_resource(uri="file:///path/to/doc.txt", text="hello").model_dump()])
        )
        assert name == "doc.txt"
        assert data == b"hello"

    def test_blob_resource(self) -> None:
        blob = base64.b64encode(b"binary data").decode()
        name, data, mime = mcp_resource_to_file(
            _read_result([_blob_resource(uri="file:///img.png", blob=blob, mime="image/png").model_dump()])
        )
        assert name == "img.png"
        assert data == b"binary data"
        assert mime == "image/png"

    def test_empty_contents_raises(self) -> None:
        with pytest.raises(UnsupportedMCPValueError):
            mcp_resource_to_file(ReadResourceResult(contents=[]))


# -----------------------------------------------------------------------
# Tests: tool wrappers
# -----------------------------------------------------------------------


class TestMCPToolFactory:
    def test_mcp_tool_to_dict(self) -> None:
        tool = Tool(
            name="my_tool",
            description="Does stuff",
            inputSchema={"type": "object", "properties": {"x": {"type": "integer"}}},
        )
        d: Any = mcp_tool(tool, _mock_client()).to_dict()
        assert d["name"] == "my_tool"
        assert d["description"] == "Does stuff"
        assert d["input_schema"]["type"] == "object"

    def test_mcp_tool_name(self) -> None:
        tool = Tool(name="my_tool", inputSchema={"type": "object"})
        runnable = mcp_tool(tool, _mock_client())
        assert runnable.name == "my_tool"

    def test_mcp_tool_no_description(self) -> None:
        tool = Tool(name="t", inputSchema={"type": "object"})
        d: Any = mcp_tool(tool, _mock_client()).to_dict()
        assert d.get("description", "") == ""

    def test_mcp_tool_with_cache_control(self) -> None:
        tool = Tool(name="t", inputSchema={"type": "object"})
        d: Any = mcp_tool(tool, _mock_client(), cache_control={"type": "ephemeral"}).to_dict()
        assert d["cache_control"] == {"type": "ephemeral"}

    def test_list_comprehension(self) -> None:
        tools = [Tool(name="t1", inputSchema={"type": "object"}), Tool(name="t2", inputSchema={"type": "object"})]
        client = _mock_client()
        result = [mcp_tool(t, client) for t in tools]
        assert len(result) == 2
        assert result[0].name == "t1"
        assert result[1].name == "t2"


class TestAsyncMCPToolFactory:
    def test_async_mcp_tool_to_dict(self) -> None:
        tool = Tool(name="async_tool", inputSchema={"type": "object"})
        d: Any = async_mcp_tool(tool, _mock_client()).to_dict()
        assert d["name"] == "async_tool"


class TestAsyncMCPToolCall:
    def test_call_success(self) -> None:
        async def _test() -> None:
            tool = Tool(name="calc", inputSchema={"type": "object"})
            call_result = CallToolResult(content=[TextContent(type="text", text="42")], isError=False)
            client = _mock_client(result=call_result)
            runnable = async_mcp_tool(tool, client)

            result = await runnable.call({"x": 1})
            assert isinstance(result, list)
            block = result[0]
            assert block["type"] == "text"
            assert block["text"] == "42"

            assert client.calls == [{"name": "calc", "arguments": {"x": 1}}]

        anyio.run(_test)

    def test_call_error(self) -> None:
        async def _test() -> None:
            tool = Tool(name="fail_tool", inputSchema={"type": "object"})
            call_result = CallToolResult(
                content=[TextContent(type="text", text="something went wrong")],
                isError=True,
            )
            client = _mock_client(result=call_result)
            runnable = async_mcp_tool(tool, client)

            with pytest.raises(ToolError, match="something went wrong") as exc_info:
                await runnable.call({})
            # ToolError carries structured content blocks
            content = list(exc_info.value.content)
            block: Any = content[0]
            assert block["type"] == "text"
            assert block["text"] == "something went wrong"

        anyio.run(_test)

    def test_call_structured_content_fallback(self) -> None:
        async def _test() -> None:
            tool = Tool(name="structured", inputSchema={"type": "object"})
            call_result = CallToolResult(content=[], structuredContent={"key": "value"}, isError=False)
            client = _mock_client(result=call_result)
            runnable = async_mcp_tool(tool, client)

            result = await runnable.call({})
            assert result == json.dumps({"key": "value"})

        anyio.run(_test)

    def test_call_empty_content_returns_empty_list(self) -> None:
        async def _test() -> None:
            tool = Tool(name="empty", inputSchema={"type": "object"})
            call_result = CallToolResult(content=[], isError=False)
            client = _mock_client(result=call_result)
            runnable = async_mcp_tool(tool, client)

            result = await runnable.call({})
            assert result == []

        anyio.run(_test)


@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
@pytest.mark.parametrize(
    "content,structured,expected",
    [
        ([], {"error": "city not found"}, '{"error": "city not found"}'),
        ([], {}, "{}"),
        ([{"type": "text", "text": "try again"}], {"error": "ignored"}, [{"type": "text", "text": "try again"}]),
        ([], None, []),
    ],
    ids=["structured-only", "empty-object", "text-takes-precedence", "no-content"],
)
def test_mcp_tool_error_preserves_structured_content(
    sync: bool, content: list[dict[str, Any]], structured: dict[str, Any] | None, expected: Any
) -> None:
    async def run() -> None:
        tool = Tool(name="lookup", inputSchema={"type": "object"})
        result = CallToolResult.model_validate({"content": content, "structuredContent": structured, "isError": True})
        client = _mock_client(result)
        with pytest.raises(ToolError) as exc_info:
            if sync:
                await run_sync(mcp_tool(tool, client).call, {})
            else:
                await async_mcp_tool(tool, client).call({})
        assert exc_info.value.content == expected
        assert client.calls == [{"name": "lookup", "arguments": {}}]

    anyio.run(run)


@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
def test_mcp_runner_sends_structured_error_to_model(sync: bool) -> None:
    tool = Tool(name="lookup", inputSchema={"type": "object"})
    result = CallToolResult.model_validate(
        {"content": [], "structuredContent": {"error": "city not found"}, "isError": True}
    )
    mcp_client = _mock_client(result)
    requests: list[dict[str, Any]] = []

    def handle(request: httpx2.Request) -> httpx2.Response:
        requests.append(json.loads(request.content))
        first = len(requests) == 1
        return httpx2.Response(
            200,
            json={
                "id": f"msg_{len(requests)}",
                "type": "message",
                "role": "assistant",
                "model": "test-model",
                "content": [{"type": "tool_use", "id": "toolu_local", "name": "lookup", "input": {}}]
                if first
                else [{"type": "text", "text": "Done"}],
                "stop_reason": "tool_use" if first else "end_turn",
                "stop_sequence": None,
                "usage": {"input_tokens": 1, "output_tokens": 1},
            },
        )

    transport = httpx2.MockTransport(handle)

    def run_runner_sync() -> None:
        with Anthropic(
            api_key="fake-local", base_url="https://mock.invalid", http_client=httpx2.Client(transport=transport)
        ) as client:
            client.beta.messages.tool_runner(
                model="test-model",
                max_tokens=128,
                messages=[{"role": "user", "content": "lookup a city"}],
                tools=[mcp_tool(tool, mcp_client)],
            ).until_done()

    async def run() -> None:
        if sync:
            await run_sync(run_runner_sync)
        else:
            async with AsyncAnthropic(
                api_key="fake-local",
                base_url="https://mock.invalid",
                http_client=httpx2.AsyncClient(transport=transport),
            ) as client:
                await client.beta.messages.tool_runner(
                    model="test-model",
                    max_tokens=128,
                    messages=[{"role": "user", "content": "lookup a city"}],
                    tools=[async_mcp_tool(tool, mcp_client)],
                ).until_done()

    anyio.run(run)
    assert len(requests) == 2
    block = requests[1]["messages"][-1]["content"][0]
    assert block["is_error"] is True
    assert block["content"] == '{"error": "city not found"}'
