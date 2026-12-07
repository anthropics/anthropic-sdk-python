from __future__ import annotations

import os

import httpx2
import pytest
from respx import MockRouter

from anthropic import Anthropic, APIStatusError, AsyncAnthropic
from anthropic._utils import path_template
from anthropic._streaming import Stream, AsyncStream

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


@pytest.mark.respx(base_url=base_url)
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
@pytest.mark.parametrize(
    ("content", "headers", "message"),
    [
        pytest.param(
            '{"error":{"message":"Something went wrong.","details":{"error_code":"example_error_code_in_body","retry_after":3},"type":"example_type_in_body"},"request_id":"example_request_id_in_body"}',
            {"request-id": "example_request_id_in_header"},
            '400 Something went wrong. (error_code: example_error_code_in_body, request_id: example_request_id_in_header, path: /foo, type: example_type_in_body)\n\n{\n  "error_code": "example_error_code_in_body",\n  "retry_after": 3\n}',
            id="message",
        ),
        pytest.param(
            '{"error":{"message":"Something went wrong."}}',
            {},
            "400 Something went wrong. (path: /foo)",
            id="message alone",
        ),
        pytest.param(
            '{"error":{"message":"Something went wrong.","details":{"error_code":"example_error_code_in_body"},"type":"example_type_in_body"},"request_id":"example_request_id_in_body"}',
            {},
            "400 Something went wrong. (error_code: example_error_code_in_body, request_id: example_request_id_in_body, path: /foo, type: example_type_in_body)",
            id="message with values only in the body",
        ),
        pytest.param(
            '{"error":{"message":"Something went wrong."}}',
            {"request-id": "example_request_id_in_header"},
            "400 Something went wrong. (request_id: example_request_id_in_header, path: /foo)",
            id="message with values only in headers",
        ),
        pytest.param(
            '{"error":{"message":"Something went wrong.","details":{"error_code":5},"type":5},"request_id":5}',
            {},
            "400 Something went wrong. (path: /foo)",
            id="message with values that are numbers",
        ),
        pytest.param(
            '{"error":{"message":"Something went wrong.","details":{"error_code":""},"type":""},"request_id":""}',
            {},
            "400 Something went wrong. (path: /foo)",
            id="message with empty values",
        ),
        pytest.param(
            '{"error":{"message":5,"details":{"error_code":"example_error_code_in_body","retry_after":3},"type":"example_type_in_body"},"request_id":"example_request_id_in_body"}',
            {"request-id": "example_request_id_in_header"},
            '400 {"error":{"message":5,"details":{"error_code":"example_error_code_in_body","retry_after":3},"type":"example_type_in_body"},"request_id":"example_request_id_in_body"} (error_code: example_error_code_in_body, request_id: example_request_id_in_header, path: /foo, type: example_type_in_body)',
            id="message that is a number",
        ),
        pytest.param(
            '{"error":{"message":"","details":{"error_code":"example_error_code_in_body"},"type":"example_type_in_body"},"request_id":"example_request_id_in_body"}',
            {"request-id": "example_request_id_in_header"},
            '400 {"error":{"message":"","details":{"error_code":"example_error_code_in_body"},"type":"example_type_in_body"},"request_id":"example_request_id_in_body"} (error_code: example_error_code_in_body, request_id: example_request_id_in_header, path: /foo, type: example_type_in_body)',
            id="empty message",
        ),
        pytest.param(
            '{"error":{"message":"Something went wrong.","details":{"retry_after":3,"error_code":"example_error_code_in_body"},"type":"example_type_in_body"},"request_id":"example_request_id_in_body"}',
            {},
            '400 Something went wrong. (error_code: example_error_code_in_body, request_id: example_request_id_in_body, path: /foo, type: example_type_in_body)\n\n{\n  "retry_after": 3,\n  "error_code": "example_error_code_in_body"\n}',
            id="details with the code last",
        ),
        pytest.param(
            '{"error":{"message":"Something went wrong.","details":{"error_code":"example_error_code_in_body","docs":"https://example.com/docs?a=1&b=2","limits":[{"max":3,"strict":true},null]},"type":"example_type_in_body"},"request_id":"example_request_id_in_body"}',
            {},
            '400 Something went wrong. (error_code: example_error_code_in_body, request_id: example_request_id_in_body, path: /foo, type: example_type_in_body)\n\n{\n  "error_code": "example_error_code_in_body",\n  "docs": "https://example.com/docs?a=1&b=2",\n  "limits": [\n    {\n      "max": 3,\n      "strict": true\n    },\n    null\n  ]\n}',
            id="details with nested values",
        ),
        pytest.param(
            '{"error":{"message":"Something went wrong.","details":{"retry_after":3}}}',
            {},
            '400 Something went wrong. (path: /foo)\n\n{\n  "retry_after": 3\n}',
            id="details without the code",
        ),
        pytest.param(
            '{"error":{"message":"Something went wrong.","details":{}}}',
            {},
            "400 Something went wrong. (path: /foo)",
            id="empty details",
        ),
        pytest.param(
            '{"error":{"message":"Something went wrong.","details":null}}',
            {},
            "400 Something went wrong. (path: /foo)",
            id="details that are null",
        ),
        pytest.param(
            '{"error":{"message":"Something went wrong.","details":"oops"}}',
            {},
            '400 Something went wrong. (path: /foo)\n\n"oops"',
            id="details that are a string",
        ),
        pytest.param(
            '{"error":{"message":"Something went wrong.","details":[{"@type":"type.googleapis.com/google.rpc.ErrorInfo","reason":"IAM_PERMISSION_DENIED"}]}}',
            {},
            '400 Something went wrong. (path: /foo)\n\n[\n  {\n    "@type": "type.googleapis.com/google.rpc.ErrorInfo",\n    "reason": "IAM_PERMISSION_DENIED"\n  }\n]',
            id="details that are an array",
        ),
        pytest.param(
            '[{"error":{"message":"Something went wrong."}}]',
            {"request-id": "example_request_id_in_header"},
            '400 [{"error":{"message":"Something went wrong."}}] (request_id: example_request_id_in_header, path: /foo)',
            id="array of errors",
        ),
        pytest.param(
            '{"message":"Something went wrong."}',
            {"request-id": "example_request_id_in_header"},
            '400 {"message":"Something went wrong."} (request_id: example_request_id_in_header, path: /foo)',
            id="top-level message",
        ),
        pytest.param(
            '{"Message":"Something went wrong."}',
            {"request-id": "example_request_id_in_header"},
            '400 {"Message":"Something went wrong."} (request_id: example_request_id_in_header, path: /foo)',
            id="capitalized Message",
        ),
        pytest.param(
            "Something went wrong.",
            {"request-id": "example_request_id_in_header"},
            "400 Something went wrong. (request_id: example_request_id_in_header, path: /foo)",
            id="plain text",
        ),
        pytest.param(
            "null",
            {"request-id": "example_request_id_in_header"},
            "400 null (request_id: example_request_id_in_header, path: /foo)",
            id="JSON null",
        ),
        pytest.param(
            "",
            {"request-id": "example_request_id_in_header"},
            "400 status code (no body) (request_id: example_request_id_in_header, path: /foo)",
            id="empty body",
        ),
    ],
)
async def test_message(
    respx_mock: MockRouter,
    sync: bool,
    client: Anthropic,
    async_client: AsyncAnthropic,
    content: str,
    headers: dict[str, str],
    message: str,
) -> None:
    respx_mock.get("/foo").mock(return_value=httpx2.Response(400, content=content, headers=headers))

    with pytest.raises(APIStatusError) as error:
        if sync:
            client.get("/foo?bar=baz", cast_to=httpx2.Response)
        else:
            await async_client.get("/foo?bar=baz", cast_to=httpx2.Response)

    assert error.value.message == message


@pytest.mark.respx(base_url=base_url)
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_message_has_the_path_as_sent(
    respx_mock: MockRouter, sync: bool, client: Anthropic, async_client: AsyncAnthropic
) -> None:
    path = path_template("/foo/{id}", id="a b/c\nd")
    respx_mock.get(path).mock(
        return_value=httpx2.Response(
            400,
            content='{"error":{"message":"Something went wrong.","details":{"error_code":"example_error_code_in_body","retry_after":3},"type":"example_type_in_body"},"request_id":"example_request_id_in_body"}',
            headers={"request-id": "example_request_id_in_header"},
        )
    )

    with pytest.raises(APIStatusError) as error:
        if sync:
            client.get(path, cast_to=httpx2.Response)
        else:
            await async_client.get(path, cast_to=httpx2.Response)

    assert (
        error.value.message
        == '400 Something went wrong. (error_code: example_error_code_in_body, request_id: example_request_id_in_header, path: /foo/a%20b%2Fc%0Ad, type: example_type_in_body)\n\n{\n  "error_code": "example_error_code_in_body",\n  "retry_after": 3\n}'
    )


@pytest.mark.respx(base_url=base_url)
@pytest.mark.parametrize("sync", [True, False], ids=["sync", "async"])
async def test_message_of_an_error_event_has_no_status_code(
    respx_mock: MockRouter, sync: bool, client: Anthropic, async_client: AsyncAnthropic
) -> None:
    respx_mock.get("/foo").mock(
        return_value=httpx2.Response(
            200,
            content='event: error\ndata: {"error":{"message":"Something went wrong.","details":{"error_code":"example_error_code_in_body","retry_after":3},"type":"example_type_in_body"},"request_id":"example_request_id_in_body"}\n\n',
            headers={"request-id": "example_request_id_in_header"},
        )
    )

    with pytest.raises(APIStatusError) as error:
        if sync:
            for _ in client.get("/foo", cast_to=object, stream=True, stream_cls=Stream[object]):
                pass
        else:
            async for _ in await async_client.get("/foo", cast_to=object, stream=True, stream_cls=AsyncStream[object]):
                pass

    assert (
        error.value.message
        == 'Something went wrong. (error_code: example_error_code_in_body, request_id: example_request_id_in_header, path: /foo, type: example_type_in_body)\n\n{\n  "error_code": "example_error_code_in_body",\n  "retry_after": 3\n}'
    )
