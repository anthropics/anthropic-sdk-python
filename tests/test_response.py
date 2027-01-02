import json
from typing import Any, List, Union, cast
from pathlib import Path
from typing_extensions import Literal, Annotated

import httpx2
import pytest
import pydantic

from anthropic import Anthropic, BaseModel, AsyncAnthropic
from anthropic._models import UnionDiscriminator
from anthropic._response import (
    APIResponse,
    BaseAPIResponse,
    AsyncAPIResponse,
    BinaryAPIResponse,
    AsyncBinaryAPIResponse,
    extract_response_type,
)
from anthropic._streaming import Stream
from anthropic._base_client import FinalRequestOptions


class ConcreteBaseAPIResponse(APIResponse[bytes]): ...


class ConcreteAPIResponse(APIResponse[List[str]]): ...


class ConcreteAsyncAPIResponse(APIResponse[httpx2.Response]): ...


def test_extract_response_type_direct_classes() -> None:
    assert extract_response_type(BaseAPIResponse[str]) == str
    assert extract_response_type(APIResponse[str]) == str
    assert extract_response_type(AsyncAPIResponse[str]) == str


def test_extract_response_type_direct_class_missing_type_arg() -> None:
    with pytest.raises(
        RuntimeError,
        match="Expected type <class 'anthropic._response.AsyncAPIResponse'> to have a type argument at index 0 but it did not",
    ):
        extract_response_type(AsyncAPIResponse)


def test_extract_response_type_concrete_subclasses() -> None:
    assert extract_response_type(ConcreteBaseAPIResponse) == bytes
    assert extract_response_type(ConcreteAPIResponse) == List[str]
    assert extract_response_type(ConcreteAsyncAPIResponse) == httpx2.Response


def test_extract_response_type_binary_response() -> None:
    assert extract_response_type(BinaryAPIResponse) == bytes
    assert extract_response_type(AsyncBinaryAPIResponse) == bytes


class PydanticModel(pydantic.BaseModel): ...


def test_response_parse_mismatched_basemodel(client: Anthropic) -> None:
    response = APIResponse(
        raw=httpx2.Response(200, content=b"foo"),
        client=client,
        stream=False,
        stream_cls=None,
        cast_to=str,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )

    with pytest.raises(
        TypeError,
        match="Pydantic models must subclass our base model type, e.g. `from anthropic import BaseModel`",
    ):
        response.parse(to=PydanticModel)


@pytest.mark.asyncio
async def test_async_response_parse_mismatched_basemodel(async_client: AsyncAnthropic) -> None:
    response = AsyncAPIResponse(
        raw=httpx2.Response(200, content=b"foo"),
        client=async_client,
        stream=False,
        stream_cls=None,
        cast_to=str,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )

    with pytest.raises(
        TypeError,
        match="Pydantic models must subclass our base model type, e.g. `from anthropic import BaseModel`",
    ):
        await response.parse(to=PydanticModel)


def test_response_parse_custom_stream(client: Anthropic) -> None:
    response = APIResponse(
        raw=httpx2.Response(200, content=b"foo"),
        client=client,
        stream=True,
        stream_cls=None,
        cast_to=str,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )

    stream = response.parse(to=Stream[int])
    assert stream._cast_to == int


@pytest.mark.asyncio
async def test_async_response_parse_custom_stream(async_client: AsyncAnthropic) -> None:
    response = AsyncAPIResponse(
        raw=httpx2.Response(200, content=b"foo"),
        client=async_client,
        stream=True,
        stream_cls=None,
        cast_to=str,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )

    stream = await response.parse(to=Stream[int])
    assert stream._cast_to == int


class CustomModel(BaseModel):
    foo: str
    bar: int


def test_response_parse_custom_model(client: Anthropic) -> None:
    response = APIResponse(
        raw=httpx2.Response(200, content=json.dumps({"foo": "hello!", "bar": 2})),
        client=client,
        stream=False,
        stream_cls=None,
        cast_to=str,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )

    obj = response.parse(to=CustomModel)
    assert obj.foo == "hello!"
    assert obj.bar == 2


@pytest.mark.asyncio
async def test_async_response_parse_custom_model(async_client: AsyncAnthropic) -> None:
    response = AsyncAPIResponse(
        raw=httpx2.Response(200, content=json.dumps({"foo": "hello!", "bar": 2})),
        client=async_client,
        stream=False,
        stream_cls=None,
        cast_to=str,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )

    obj = await response.parse(to=CustomModel)
    assert obj.foo == "hello!"
    assert obj.bar == 2


def test_response_basemodel_request_id(client: Anthropic) -> None:
    response = APIResponse(
        raw=httpx2.Response(
            200,
            headers={"request-id": "my-req-id", "anthropic-workspace-id": "wrkspc_123"},
            content=json.dumps({"foo": "hello!", "bar": 2}),
        ),
        client=client,
        stream=False,
        stream_cls=None,
        cast_to=str,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )
    obj = response.parse(to=CustomModel)
    assert obj._request_id == "my-req-id"
    assert obj._workspace_id == "wrkspc_123"
    assert obj.foo == "hello!"
    assert obj.bar == 2
    assert obj.to_dict() == {"foo": "hello!", "bar": 2}


@pytest.mark.asyncio
async def test_async_response_basemodel_request_id(client: Anthropic) -> None:
    response = AsyncAPIResponse(
        raw=httpx2.Response(
            200,
            headers={"request-id": "my-req-id", "anthropic-workspace-id": "wrkspc_123"},
            content=json.dumps({"foo": "hello!", "bar": 2}),
        ),
        client=client,
        stream=False,
        stream_cls=None,
        cast_to=str,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )
    obj = await response.parse(to=CustomModel)
    assert obj._request_id == "my-req-id"
    assert obj._workspace_id == "wrkspc_123"
    assert obj.foo == "hello!"
    assert obj.bar == 2
    assert obj.to_dict() == {"foo": "hello!", "bar": 2}


def test_response_parse_annotated_type(client: Anthropic) -> None:
    response = APIResponse(
        raw=httpx2.Response(200, content=json.dumps({"foo": "hello!", "bar": 2})),
        client=client,
        stream=False,
        stream_cls=None,
        cast_to=str,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )

    obj = response.parse(
        to=cast("type[CustomModel]", Annotated[CustomModel, "random metadata"]),
    )
    assert obj.foo == "hello!"
    assert obj.bar == 2


async def test_async_response_parse_annotated_type(async_client: AsyncAnthropic) -> None:
    response = AsyncAPIResponse(
        raw=httpx2.Response(200, content=json.dumps({"foo": "hello!", "bar": 2})),
        client=async_client,
        stream=False,
        stream_cls=None,
        cast_to=str,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )

    obj = await response.parse(
        to=cast("type[CustomModel]", Annotated[CustomModel, "random metadata"]),
    )
    assert obj.foo == "hello!"
    assert obj.bar == 2


@pytest.mark.parametrize(
    "content, expected",
    [
        ("false", False),
        ("true", True),
        ("False", False),
        ("True", True),
        ("TrUe", True),
        ("FalSe", False),
    ],
)
def test_response_parse_bool(client: Anthropic, content: str, expected: bool) -> None:
    response = APIResponse(
        raw=httpx2.Response(200, content=content),
        client=client,
        stream=False,
        stream_cls=None,
        cast_to=str,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )

    result = response.parse(to=bool)
    assert result is expected


@pytest.mark.parametrize(
    "content, expected",
    [
        ("false", False),
        ("true", True),
        ("False", False),
        ("True", True),
        ("TrUe", True),
        ("FalSe", False),
    ],
)
async def test_async_response_parse_bool(client: AsyncAnthropic, content: str, expected: bool) -> None:
    response = AsyncAPIResponse(
        raw=httpx2.Response(200, content=content),
        client=client,
        stream=False,
        stream_cls=None,
        cast_to=str,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )

    result = await response.parse(to=bool)
    assert result is expected


class OtherModel(BaseModel):
    a: str


@pytest.mark.parametrize("client", [False], indirect=True)  # loose validation
def test_response_parse_expect_model_union_non_json_content(client: Anthropic) -> None:
    response = APIResponse(
        raw=httpx2.Response(200, content=b"foo", headers={"Content-Type": "application/text"}),
        client=client,
        stream=False,
        stream_cls=None,
        cast_to=str,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )

    obj = response.parse(to=cast(Any, Union[CustomModel, OtherModel]))
    assert isinstance(obj, str)
    assert obj == "foo"


@pytest.mark.asyncio
@pytest.mark.parametrize("async_client", [False], indirect=True)  # loose validation
async def test_async_response_parse_expect_model_union_non_json_content(async_client: AsyncAnthropic) -> None:
    response = AsyncAPIResponse(
        raw=httpx2.Response(200, content=b"foo", headers={"Content-Type": "application/text"}),
        client=async_client,
        stream=False,
        stream_cls=None,
        cast_to=str,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )

    obj = await response.parse(to=cast(Any, Union[CustomModel, OtherModel]))
    assert isinstance(obj, str)
    assert obj == "foo"


def test_response_parse_pep604_union(client: Anthropic) -> None:
    response = APIResponse(
        raw=httpx2.Response(200, content=json.dumps({"a": "hello!"}), headers={"Content-Type": "application/json"}),
        client=client,
        stream=False,
        stream_cls=None,
        cast_to=str,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )

    obj = response.parse(to=cast(Any, CustomModel | OtherModel))
    assert isinstance(obj, OtherModel)
    assert obj.a == "hello!"


@pytest.mark.asyncio
async def test_async_response_parse_pep604_union(async_client: AsyncAnthropic) -> None:
    response = AsyncAPIResponse(
        raw=httpx2.Response(200, content=json.dumps({"a": "hello!"}), headers={"Content-Type": "application/json"}),
        client=async_client,
        stream=False,
        stream_cls=None,
        cast_to=str,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )

    obj = await response.parse(to=cast(Any, CustomModel | OtherModel))
    assert isinstance(obj, OtherModel)
    assert obj.a == "hello!"


class Cat(BaseModel):
    type: Literal["cat"]


class Dog(BaseModel):
    type: Literal["dog"]
    age: int


Pet = cast(Any, Annotated[Union[Cat, Dog], UnionDiscriminator("type")])


@pytest.mark.parametrize("client", [False], indirect=True)
def test_response_parse_discriminated_union_invalid_data(client: Anthropic) -> None:
    response = APIResponse(
        raw=httpx2.Response(200, json={"type": "dog", "age": "unknown"}),
        client=client,
        stream=False,
        stream_cls=None,
        cast_to=Pet,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )

    obj = response.parse()
    assert isinstance(obj, Dog)


@pytest.mark.asyncio
@pytest.mark.parametrize("async_client", [False], indirect=True)
async def test_async_response_parse_discriminated_union_invalid_data(async_client: AsyncAnthropic) -> None:
    response = AsyncAPIResponse(
        raw=httpx2.Response(200, json={"type": "dog", "age": "unknown"}),
        client=async_client,
        stream=False,
        stream_cls=None,
        cast_to=Pet,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )

    obj = await response.parse()
    assert isinstance(obj, Dog)


def test_response_parse_json_content_type_case_insensitive(client: Anthropic) -> None:
    response = APIResponse(
        raw=httpx2.Response(
            200,
            content=b'{"foo": "bar"}',
            headers={"Content-Type": "Application/JSON; Charset=UTF-8"},
            request=httpx2.Request("GET", "/foo"),
        ),
        client=client,
        stream=False,
        stream_cls=None,
        cast_to=str,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )

    obj = response.parse(to=object)
    assert obj == {"foo": "bar"}


@pytest.mark.asyncio
async def test_async_response_parse_json_content_type_case_insensitive(async_client: AsyncAnthropic) -> None:
    response = AsyncAPIResponse(
        raw=httpx2.Response(
            200,
            content=b'{"foo": "bar"}',
            headers={"Content-Type": "Application/JSON; Charset=UTF-8"},
            request=httpx2.Request("GET", "/foo"),
        ),
        client=async_client,
        stream=False,
        stream_cls=None,
        cast_to=str,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )

    obj = await response.parse(to=object)
    assert obj == {"foo": "bar"}


def test_binary_response_replaces_the_file_at_a_relative_path(
    client: Anthropic, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    Path("saved").symlink_to("target")
    Path("target").write_bytes(b"old, and longer")
    response = BinaryAPIResponse(
        raw=httpx2.Response(200, content=b"new"),
        client=client,
        stream=False,
        stream_cls=None,
        cast_to=bytes,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )

    response.write_to_file("saved")

    assert Path("target").read_bytes() == b"new"


@pytest.mark.asyncio
async def test_async_binary_response_replaces_the_file_at_a_relative_path(
    async_client: AsyncAnthropic, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    Path("saved").symlink_to("target")
    Path("target").write_bytes(b"old, and longer")
    response = AsyncBinaryAPIResponse(
        raw=httpx2.Response(200, content=b"new"),
        client=async_client,
        stream=False,
        stream_cls=None,
        cast_to=bytes,
        options=FinalRequestOptions.construct(method="get", url="/foo"),
    )

    await response.write_to_file("saved")

    assert Path("target").read_bytes() == b"new"
