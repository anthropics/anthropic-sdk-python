import json
import pickle
import asyncio
import contextvars
from typing import Any, List, Annotated, cast
from typing_extensions import override

import httpx2
import pytest
import pydantic
from respx import MockRouter
from pydantic import Field, BaseModel
from inline_snapshot import external, snapshot

from anthropic import Anthropic, AsyncAnthropic, _compat
from anthropic.types import ParsedMessage
from anthropic.types.beta.parsed_beta_message import ParsedBetaMessage

from ..streaming.helpers import get_response, to_async_iter


class OrderItem(BaseModel):
    product_name: str
    price: float
    quantity: int


class OrderDetails(BaseModel):
    items: List[OrderItem]
    total: float


class Address(BaseModel):
    city: str


class Shipment(BaseModel):
    address: Address = Field(description="Where to ship")


MESSAGE = {
    "id": "msg_01Speed",
    "type": "message",
    "role": "assistant",
    "model": "claude-sonnet-5-5",
    "content": [{"type": "text", "text": "Hello there!"}],
    "stop_reason": "end_turn",
    "stop_sequence": None,
    "usage": {"input_tokens": 10, "output_tokens": 5},
}


@pytest.mark.skipif(_compat.PYDANTIC_V1, reason="structured outputs not supported with pydantic v1")
class TestSyncParse:
    @pytest.mark.parametrize(
        "http_snapshot",
        [
            cast(Any, external("uuid:c11eefc7-fff0-4466-8453-42eef73b8876.json")),
        ],
    )
    def test_parse_with_pydantic_model(self, snapshot_client: Anthropic) -> None:
        """Test sync messages.parse() with a Pydantic model output_format."""

        response = snapshot_client.messages.parse(
            model="claude-sonnet-5-5",
            messages=[
                {
                    "role": "user",
                    "content": "Extract: I want to order 2 Green Tea at $5.50 each",
                }
            ],
            output_format=OrderItem,
            max_tokens=1024,
        )

        assert response.parsed_output is not None
        assert isinstance(response.parsed_output, OrderItem)
        assert response.parsed_output.product_name == "Green Tea"
        assert response.parsed_output.price == 5.5
        assert response.parsed_output.quantity == 2

    @pytest.mark.parametrize(
        "http_snapshot",
        [
            cast(Any, external("uuid:bd7029d5-d8d4-4e06-be3a-2ac9c60803a6.json")),
        ],
    )
    def test_parse_with_nested_pydantic_model(self, snapshot_client: Anthropic) -> None:
        """Test sync messages.parse() with nested Pydantic models."""

        response = snapshot_client.messages.parse(
            model="claude-sonnet-5-5",
            messages=[
                {
                    "role": "user",
                    "content": "Extract order: 2 Green Tea at $5.50 and 1 Coffee at $3.00. Total $14.",
                }
            ],
            output_format=OrderDetails,
            max_tokens=1024,
        )

        assert response.parsed_output is not None
        assert isinstance(response.parsed_output, OrderDetails)
        assert len(response.parsed_output.items) == 2
        assert response.parsed_output.items[0].product_name == "Green Tea"
        assert response.parsed_output.total == 14.0

    def test_parse_forwards_speed(self, client: Anthropic, respx_mock: MockRouter) -> None:
        """Test sync messages.parse() sends speed in the request body."""

        respx_mock.post("/v1/messages").mock(return_value=httpx2.Response(200, json=MESSAGE))

        client.messages.parse(
            model="claude-sonnet-5-5",
            messages=[{"role": "user", "content": "Say hello there!"}],
            max_tokens=1024,
            speed="fast",
        )

        request_body = json.loads(respx_mock.calls.last.request.content)
        assert request_body["speed"] == "fast"

    def test_parse_forwards_create_params(self, client: Anthropic, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(return_value=httpx2.Response(200, json=MESSAGE))

        client.messages.parse(
            model="claude-sonnet-5-5",
            messages=[{"role": "user", "content": "Say hello there!"}],
            max_tokens=1024,
            cache_control={"type": "ephemeral"},
            container="container_fake",
            inference_geo="us",
            user_profile_id="uprof_fake",
            workspace_id="wrkspc_fake",
        )

        request = respx_mock.calls.last.request
        assert json.loads(request.content) == {
            "model": "claude-sonnet-5-5",
            "messages": [{"role": "user", "content": "Say hello there!"}],
            "max_tokens": 1024,
            "cache_control": {"type": "ephemeral"},
            "container": "container_fake",
            "inference_geo": "us",
        }
        assert request.headers["anthropic-user-profile-id"] == "uprof_fake"
        assert request.headers["anthropic-workspace-id"] == "wrkspc_fake"

    def test_parse_header_params_precedence(self, client: Anthropic, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(return_value=httpx2.Response(200, json=MESSAGE))
        client = client.with_options(
            default_headers={"anthropic-user-profile-id": "uprof_client", "anthropic-workspace-id": "wrkspc_client"}
        )

        client.messages.parse(
            model="claude-sonnet-5-5",
            messages=[{"role": "user", "content": "Say hello there!"}],
            max_tokens=1024,
        )

        headers = respx_mock.calls.last.request.headers
        assert headers["anthropic-user-profile-id"] == "uprof_client"
        assert headers["anthropic-workspace-id"] == "wrkspc_client"

        client.messages.parse(
            model="claude-sonnet-5-5",
            messages=[{"role": "user", "content": "Say hello there!"}],
            max_tokens=1024,
            user_profile_id="uprof_param",
            workspace_id="wrkspc_param",
            extra_headers={"anthropic-workspace-id": "wrkspc_extra"},
        )

        headers = respx_mock.calls.last.request.headers
        assert headers["anthropic-user-profile-id"] == "uprof_param"
        assert headers["anthropic-workspace-id"] == "wrkspc_extra"

    @pytest.mark.parametrize("beta", [False, True])
    def test_parse_returns_an_empty_list(self, client: Anthropic, respx_mock: MockRouter, beta: bool) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, json={**MESSAGE, "content": [{"type": "text", "text": "[]"}]})
        )

        message = (client.beta.messages if beta else client.messages).parse(
            model="claude-sonnet-5-5",
            messages=[{"role": "user", "content": "List the order IDs."}],
            max_tokens=1024,
            output_format=list[int],
        )

        assert message.parsed_output == []

    @pytest.mark.parametrize("beta", [False, True])
    def test_parse_and_stream_create_no_message_class(
        self, client: Anthropic, respx_mock: MockRouter, beta: bool
    ) -> None:
        respx_mock.post("/v1/messages").mock(
            side_effect=[
                httpx2.Response(200, json={**MESSAGE, "content": [{"type": "text", "text": '{"city": "Paris"}'}]}),
                httpx2.Response(200, content=get_response("basic_response.txt")),
            ]
        )
        messages = client.beta.messages if beta else client.messages
        message_class = ParsedBetaMessage if beta else ParsedMessage
        subclasses = message_class.__subclasses__()

        def parse_then_stream() -> object:
            message = messages.parse(
                model="claude-sonnet-5-5",
                messages=[{"role": "user", "content": "Which city?"}],
                max_tokens=1024,
                output_format=Address,
            )
            with messages.stream(
                model="claude-sonnet-5-5",
                messages=[{"role": "user", "content": "Say hello there!"}],
                max_tokens=1024,
            ) as stream:
                stream.until_done()
            return message

        # pydantic caches the classes it creates per context, so a new context, like a new thread, starts without any
        message = contextvars.Context().run(parse_then_stream)

        assert type(message) is message_class
        assert message_class.__subclasses__() == subclasses
        assert pickle.loads(pickle.dumps(message)) == message

    @pytest.mark.parametrize("beta", [False, True])
    def test_parse_sends_nested_model_field_description(
        self, client: Anthropic, respx_mock: MockRouter, beta: bool
    ) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(
                200, json={**MESSAGE, "content": [{"type": "text", "text": '{"address": {"city": "Paris"}}'}]}
            )
        )

        (client.beta.messages if beta else client.messages).parse(
            model="claude-sonnet-5-5",
            messages=[{"role": "user", "content": "Ship it to Paris."}],
            max_tokens=1024,
            output_format=Shipment,
        )

        request_body = json.loads(respx_mock.calls.last.request.content)
        assert request_body["output_config"]["format"]["schema"]["properties"]["address"] == {
            "$ref": "#/$defs/Address",
            "description": "Where to ship",
        }

    @pytest.mark.parametrize("beta", [False, True])
    def test_parse_sends_a_list_of_types(self, client: Anthropic, respx_mock: MockRouter, beta: bool) -> None:
        class Contact(BaseModel):
            nickname: Annotated[str | None, pydantic.WithJsonSchema({"type": ["string", "null"]})]

        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(
                200, json={**MESSAGE, "content": [{"type": "text", "text": '{"nickname": null}'}]}
            )
        )

        message = (client.beta.messages if beta else client.messages).parse(
            model="claude-sonnet-5-5",
            messages=[{"role": "user", "content": "Does Ada have a nickname?"}],
            max_tokens=1024,
            output_format=Contact,
        )

        request_body = json.loads(respx_mock.calls.last.request.content)
        assert request_body["output_config"]["format"]["schema"]["properties"]["nickname"] == {
            "type": ["string", "null"],
            "title": "Nickname",
        }
        assert message.parsed_output == Contact(nickname=None)

    @pytest.mark.parametrize("beta", [False, True])
    def test_parse_gives_each_call_a_schema_of_its_own(self, respx_mock: MockRouter, beta: bool) -> None:
        schemas: List[Any] = []

        class Parcel(BaseModel):
            note: str | None = Field(json_schema_extra={"description": {"language": "en"}})

        class Client(Anthropic):
            @override
            def post(self, *args: Any, **kwargs: Any) -> Any:
                schemas.append(kwargs["body"]["output_config"]["format"]["schema"])
                return cast(Any, super().post(*args, **kwargs))

        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, json={**MESSAGE, "content": [{"type": "text", "text": '{"note": null}'}]})
        )
        client = Client(api_key="my-anthropic-api-key")

        def parse() -> bytes:
            (client.beta.messages if beta else client.messages).parse(
                model="claude-sonnet-5-5",
                messages=[{"role": "user", "content": "Any note?"}],
                max_tokens=1024,
                output_format=Parcel,
            )
            return respx_mock.calls.last.request.content

        sent = parse()
        schemas[0]["properties"]["note"]["anyOf"][0].clear()
        schemas[0]["properties"]["note"]["description"].clear()

        assert parse() == sent


@pytest.mark.skipif(_compat.PYDANTIC_V1, reason="structured outputs not supported with pydantic v1")
class TestAsyncParse:
    @pytest.mark.parametrize(
        "http_snapshot",
        [
            cast(Any, external("uuid:924cfccc-c863-44ed-9838-c36b37416eaf.json")),
        ],
    )
    async def test_parse_with_pydantic_model(self, async_snapshot_client: AsyncAnthropic) -> None:
        """Test async messages.parse() with a Pydantic model output_format."""

        response = await async_snapshot_client.messages.parse(
            model="claude-sonnet-5-5",
            messages=[
                {
                    "role": "user",
                    "content": "Extract: I want to order 2 Green Tea at $5.50 each",
                }
            ],
            output_format=OrderItem,
            max_tokens=1024,
        )

        assert response.parsed_output is not None
        assert isinstance(response.parsed_output, OrderItem)
        assert response.parsed_output.product_name == "Green Tea"
        assert response.parsed_output.price == 5.5
        assert response.parsed_output.quantity == 2

    @pytest.mark.parametrize(
        "http_snapshot",
        [
            cast(Any, external("uuid:d743d628-16aa-4c9f-ae78-51deb578f746.json")),
        ],
    )
    async def test_parse_with_nested_pydantic_model(self, async_snapshot_client: AsyncAnthropic) -> None:
        """Test async messages.parse() with nested Pydantic models."""

        response = await async_snapshot_client.messages.parse(
            model="claude-sonnet-5-5",
            messages=[
                {
                    "role": "user",
                    "content": "Extract order: 2 Green Tea at $5.50 and 1 Coffee at $3.00. Total $14.",
                }
            ],
            output_format=OrderDetails,
            max_tokens=1024,
        )

        assert response.parsed_output is not None
        assert isinstance(response.parsed_output, OrderDetails)
        assert len(response.parsed_output.items) == 2
        assert response.parsed_output.items[0].product_name == "Green Tea"
        assert response.parsed_output.total == 14.0

    async def test_parse_forwards_speed(self, async_client: AsyncAnthropic, respx_mock: MockRouter) -> None:
        """Test async messages.parse() sends speed in the request body."""

        respx_mock.post("/v1/messages").mock(return_value=httpx2.Response(200, json=MESSAGE))

        await async_client.messages.parse(
            model="claude-sonnet-5-5",
            messages=[{"role": "user", "content": "Say hello there!"}],
            max_tokens=1024,
            speed="fast",
        )

        request_body = json.loads(respx_mock.calls.last.request.content)
        assert request_body["speed"] == "fast"

    async def test_parse_forwards_create_params(self, async_client: AsyncAnthropic, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(return_value=httpx2.Response(200, json=MESSAGE))

        await async_client.messages.parse(
            model="claude-sonnet-5-5",
            messages=[{"role": "user", "content": "Say hello there!"}],
            max_tokens=1024,
            cache_control={"type": "ephemeral"},
            container="container_fake",
            inference_geo="us",
            user_profile_id="uprof_fake",
            workspace_id="wrkspc_fake",
        )

        request = respx_mock.calls.last.request
        assert json.loads(request.content) == {
            "model": "claude-sonnet-5-5",
            "messages": [{"role": "user", "content": "Say hello there!"}],
            "max_tokens": 1024,
            "cache_control": {"type": "ephemeral"},
            "container": "container_fake",
            "inference_geo": "us",
        }
        assert request.headers["anthropic-user-profile-id"] == "uprof_fake"
        assert request.headers["anthropic-workspace-id"] == "wrkspc_fake"

    async def test_parse_header_params_precedence(self, async_client: AsyncAnthropic, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(return_value=httpx2.Response(200, json=MESSAGE))
        async_client = async_client.with_options(
            default_headers={"anthropic-user-profile-id": "uprof_client", "anthropic-workspace-id": "wrkspc_client"}
        )

        await async_client.messages.parse(
            model="claude-sonnet-5-5",
            messages=[{"role": "user", "content": "Say hello there!"}],
            max_tokens=1024,
        )

        headers = respx_mock.calls.last.request.headers
        assert headers["anthropic-user-profile-id"] == "uprof_client"
        assert headers["anthropic-workspace-id"] == "wrkspc_client"

        await async_client.messages.parse(
            model="claude-sonnet-5-5",
            messages=[{"role": "user", "content": "Say hello there!"}],
            max_tokens=1024,
            user_profile_id="uprof_param",
            workspace_id="wrkspc_param",
            extra_headers={"anthropic-workspace-id": "wrkspc_extra"},
        )

        headers = respx_mock.calls.last.request.headers
        assert headers["anthropic-user-profile-id"] == "uprof_param"
        assert headers["anthropic-workspace-id"] == "wrkspc_extra"

    @pytest.mark.parametrize("beta", [False, True])
    async def test_parse_and_stream_create_no_message_class(
        self, async_client: AsyncAnthropic, respx_mock: MockRouter, beta: bool
    ) -> None:
        respx_mock.post("/v1/messages").mock(
            side_effect=[
                httpx2.Response(200, json={**MESSAGE, "content": [{"type": "text", "text": '{"city": "Paris"}'}]}),
                httpx2.Response(200, content=to_async_iter(get_response("basic_response.txt"))),
            ]
        )
        messages = async_client.beta.messages if beta else async_client.messages
        message_class = ParsedBetaMessage if beta else ParsedMessage
        subclasses = message_class.__subclasses__()

        async def parse_then_stream() -> object:
            message = await messages.parse(
                model="claude-sonnet-5-5",
                messages=[{"role": "user", "content": "Which city?"}],
                max_tokens=1024,
                output_format=Address,
            )
            async with messages.stream(
                model="claude-sonnet-5-5",
                messages=[{"role": "user", "content": "Say hello there!"}],
                max_tokens=1024,
            ) as stream:
                await stream.until_done()
            return message

        # pydantic caches the classes it creates per context, and a task runs in a copy of the context that creates it
        message = await contextvars.Context().run(asyncio.ensure_future, parse_then_stream())

        assert type(message) is message_class
        assert message_class.__subclasses__() == subclasses
        assert pickle.loads(pickle.dumps(message)) == message

    @pytest.mark.parametrize("beta", [False, True])
    async def test_parse_sends_nested_model_field_description(
        self, async_client: AsyncAnthropic, respx_mock: MockRouter, beta: bool
    ) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(
                200, json={**MESSAGE, "content": [{"type": "text", "text": '{"address": {"city": "Paris"}}'}]}
            )
        )

        await (async_client.beta.messages if beta else async_client.messages).parse(
            model="claude-sonnet-5-5",
            messages=[{"role": "user", "content": "Ship it to Paris."}],
            max_tokens=1024,
            output_format=Shipment,
        )

        request_body = json.loads(respx_mock.calls.last.request.content)
        assert request_body["output_config"]["format"]["schema"]["properties"]["address"] == {
            "$ref": "#/$defs/Address",
            "description": "Where to ship",
        }

    @pytest.mark.parametrize("beta", [False, True])
    async def test_parse_sends_a_list_of_types(
        self, async_client: AsyncAnthropic, respx_mock: MockRouter, beta: bool
    ) -> None:
        class Contact(BaseModel):
            nickname: Annotated[str | None, pydantic.WithJsonSchema({"type": ["string", "null"]})]

        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(
                200, json={**MESSAGE, "content": [{"type": "text", "text": '{"nickname": null}'}]}
            )
        )

        message = await (async_client.beta.messages if beta else async_client.messages).parse(
            model="claude-sonnet-5-5",
            messages=[{"role": "user", "content": "Does Ada have a nickname?"}],
            max_tokens=1024,
            output_format=Contact,
        )

        request_body = json.loads(respx_mock.calls.last.request.content)
        assert request_body["output_config"]["format"]["schema"]["properties"]["nickname"] == {
            "type": ["string", "null"],
            "title": "Nickname",
        }
        assert message.parsed_output == Contact(nickname=None)

    @pytest.mark.parametrize("beta", [False, True])
    async def test_parse_gives_each_call_a_schema_of_its_own(self, respx_mock: MockRouter, beta: bool) -> None:
        schemas: List[Any] = []

        class Parcel(BaseModel):
            note: str | None = Field(json_schema_extra={"description": {"language": "en"}})

        class Client(AsyncAnthropic):
            @override
            async def post(self, *args: Any, **kwargs: Any) -> Any:
                schemas.append(kwargs["body"]["output_config"]["format"]["schema"])
                return await cast(Any, super()).post(*args, **kwargs)

        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(200, json={**MESSAGE, "content": [{"type": "text", "text": '{"note": null}'}]})
        )
        client = Client(api_key="my-anthropic-api-key")

        async def parse() -> bytes:
            await (client.beta.messages if beta else client.messages).parse(
                model="claude-sonnet-5-5",
                messages=[{"role": "user", "content": "Any note?"}],
                max_tokens=1024,
                output_format=Parcel,
            )
            return respx_mock.calls.last.request.content

        sent = await parse()
        schemas[0]["properties"]["note"]["anyOf"][0].clear()
        schemas[0]["properties"]["note"]["description"].clear()

        assert await parse() == sent


@pytest.mark.skipif(_compat.PYDANTIC_V1, reason="structured outputs not supported with pydantic v1")
class TestAsyncStream:
    @pytest.mark.parametrize(
        "http_snapshot",
        [
            cast(Any, external("uuid:a8b7dbb8-2321-4624-abdb-7ba2136b5c38.json")),
        ],
    )
    async def test_stream_with_raw_schema(self, async_snapshot_client: AsyncAnthropic) -> None:
        """Test async messages.stream() with raw JSON schema via output_config."""

        async with async_snapshot_client.messages.stream(
            model="claude-sonnet-5-5",
            messages=[
                {
                    "role": "user",
                    "content": "Extract order IDs from the following text:\n\nOrder 12345\nOrder 67890",
                }
            ],
            output_config={
                "format": {
                    "type": "json_schema",
                    "schema": {
                        "type": "array",
                        "items": {"type": "integer"},
                    },
                },
            },
            max_tokens=1024,
        ) as stream:
            response = await stream.get_final_message()

        content_block = response.content[0]
        assert content_block.type == "text"
        assert content_block.text == snapshot("[12345,67890]")
