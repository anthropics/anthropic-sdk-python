from copy import deepcopy
from enum import Enum
from typing import Any, Literal
from typing_extensions import override

import pytest
import pydantic
from inline_snapshot import snapshot

from anthropic._compat import PYDANTIC_V1
from anthropic.lib._parse._transform import transform_schema, to_json_output_format


def test_ref_schema():
    schema = {"$ref": "#/components/schemas/SomeSchema"}
    result = transform_schema(schema)
    assert result == snapshot({"$ref": "#/components/schemas/SomeSchema"})


def test_ref_schema_with_defs():
    # Pydantic v2 emits this shape for `RootModel` types: a root-level
    # `$ref` with sibling `$defs` holding the referenced schema.
    schema = {
        "$ref": "#/$defs/Tier",
        "$defs": {
            "Tier": {
                "type": "string",
                "enum": ["free", "pro", "enterprise"],
                "title": "Tier",
            }
        },
    }
    result = transform_schema(schema)
    assert result == snapshot(
        {
            "$defs": {
                "Tier": {
                    "enum": ["free", "pro", "enterprise"],
                    "title": "Tier",
                }
            },
            "$ref": "#/$defs/Tier",
        }
    )


@pytest.mark.skipif(PYDANTIC_V1, reason="structured outputs not supported with pydantic v1")
def test_keeps_description_beside_ref() -> None:
    class Color(Enum):
        red = "red"
        blue = "blue"

    class Address(pydantic.BaseModel):
        city: str

    class Order(pydantic.BaseModel):
        color: Color = pydantic.Field(description="The paint color")
        shipping: Address = pydantic.Field(description="Where to ship")
        billing: Address

    assert transform_schema(Order)["properties"] == {
        "color": {"$ref": "#/$defs/Color", "description": "The paint color"},
        "shipping": {"$ref": "#/$defs/Address", "description": "Where to ship"},
        "billing": {"$ref": "#/$defs/Address"},
    }


@pytest.mark.skipif(PYDANTIC_V1, reason="structured outputs not supported with pydantic v1")
def test_keeps_root_model_docstring_beside_ref() -> None:
    class Color(Enum):
        red = "red"
        blue = "blue"

    class Address(pydantic.BaseModel):
        city: str

    class Paint(pydantic.RootModel[Color]):
        """The paint color"""

    class Destination(pydantic.RootModel[Address]):
        """Where to ship"""

    schemas = [transform_schema(model) for model in (Paint, Destination)]

    assert [{key: value for key, value in schema.items() if key != "$defs"} for schema in schemas] == [
        {"$ref": "#/$defs/Color", "description": "The paint color"},
        {"$ref": "#/$defs/Address", "description": "Where to ship"},
    ]


def test_anyof_schema():
    schema = {
        "anyOf": [
            {"type": "string"},
            {"type": "integer", "minimum": 1},
        ]
    }
    result = transform_schema(schema)
    assert result == snapshot(
        {
            "anyOf": [
                {"type": "string"},
                {
                    "type": "integer",
                    "description": "{minimum: 1}",
                },
            ]
        }
    )


def test_enum_schema():
    schema = {
        "type": "string",
        "enum": [
            "foo",
            "bar",
        ],
    }
    result = transform_schema(schema)
    assert result == snapshot({"enum": ["foo", "bar"]})


@pytest.mark.parametrize(
    ("schema", "expected"),
    [
        ({"type": "string", "const": "a"}, {"const": "a"}),
        ({"type": "null", "const": None}, {"const": None}),
        ({"type": "integer", "enum": [1, 2]}, {"enum": [1, 2]}),
        ({"const": "a"}, {"const": "a"}),
        ({"enum": ["a", 1, None]}, {"enum": ["a", 1, None]}),
        ({"type": ["string", "null"], "enum": ["a", None]}, {"enum": ["a", None]}),
    ],
)
def test_keeps_const_and_enum_and_drops_type(schema: dict[str, Any], expected: dict[str, Any]) -> None:
    assert transform_schema(schema) == expected


@pytest.mark.parametrize(
    ("schema", "expected"),
    [
        ({"type": "array", "const": [1]}, {"type": "array", "description": "{const: [1]}"}),
        ({"type": "array", "enum": [[1], [2]]}, {"type": "array", "description": "{enum: [[1], [2]]}"}),
        ({"type": "string", "enum": []}, {"type": "string", "description": "{enum: []}"}),
    ],
)
def test_moves_unsupported_const_and_enum_into_description(schema: dict[str, Any], expected: dict[str, Any]) -> None:
    assert transform_schema(schema) == expected


@pytest.mark.parametrize(
    "schema",
    [
        {"title": "Untyped"},
        {"const": [1]},
        {"enum": [{"x": 1}]},
        {"enum": []},
    ],
)
def test_raises_without_a_type_or_a_kept_const_or_enum(schema: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        transform_schema(schema)


@pytest.mark.skipif(PYDANTIC_V1, reason="structured outputs not supported with pydantic v1")
def test_keeps_pydantic_literals() -> None:
    class Model(pydantic.BaseModel):
        one: Literal["a"]
        two: Literal["a", "b"]
        mixed: Literal["a", 1]

    assert transform_schema(Model)["properties"] == {
        "one": {"const": "a", "title": "One"},
        "two": {"enum": ["a", "b"], "title": "Two"},
        "mixed": {"enum": ["a", 1], "title": "Mixed"},
    }


def test_allof():
    schema = {
        "allOf": [
            {"type": "object", "properties": {"name": {"type": "string"}}},
            {"type": "object", "properties": {"age": {"type": "integer", "minimum": 0}}},
        ]
    }
    result = transform_schema(schema)
    assert result == snapshot(
        {
            "allOf": [
                {
                    "type": "object",
                    "properties": {"name": {"type": "string"}},
                    "additionalProperties": False,
                },
                {
                    "type": "object",
                    "properties": {"age": {"type": "integer", "description": "{minimum: 0}"}},
                    "additionalProperties": False,
                },
            ]
        }
    )


def test_object_schema():
    schema = {
        "type": "object",
        "properties": {
            "name": {"type": "string", "default": "John"},
            "age": {"type": "integer", "minimum": 0},
        },
        "required": ["name"],
        "description": "Person object",
    }
    result = transform_schema(schema)
    assert result == snapshot(
        {
            "type": "object",
            "description": "Person object",
            "properties": {
                "name": {"type": "string", "description": "{default: John}"},
                "age": {"type": "integer", "description": "{minimum: 0}"},
            },
            "additionalProperties": False,
            "required": ["name"],
        }
    )


def test_array_schema():
    schema = {
        "type": "array",
        "items": {"type": "string"},
        "minItems": 2,
        "description": "A list of strings",
    }
    result = transform_schema(schema)
    assert result == snapshot(
        {
            "type": "array",
            "description": """\
A list of strings

{minItems: 2}\
""",
            "items": {"type": "string"},
        }
    )


def test_array_tuple_prefix_items_and_boolean_items() -> None:
    closed_tuple = {
        "type": "array",
        "prefixItems": [{"type": "integer", "minimum": 0}, {"type": "string"}],
        "items": False,
    }
    assert transform_schema(closed_tuple) == {
        "type": "array",
        "items": {
            "anyOf": [
                {"type": "integer", "description": "{minimum: 0}"},
                {"type": "string"},
            ]
        },
        "description": "{prefixItems: [{'type': 'integer', 'minimum': 0}, {'type': 'string'}], items: False}",
    }

    open_typed_tuple = {
        "type": "array",
        "prefixItems": [{"type": "integer"}],
        "items": {"type": "string"},
        "minItems": 2,
    }
    assert transform_schema(open_typed_tuple) == {
        "type": "array",
        "items": {
            "anyOf": [
                {"type": "integer"},
                {"type": "string"},
            ]
        },
        "description": "{prefixItems: [{'type': 'integer'}], items: {'type': 'string'}, minItems: 2}",
    }

    open_untyped_tuple = {
        "type": "array",
        "prefixItems": [{"type": "integer"}],
    }
    assert transform_schema(open_untyped_tuple) == {
        "type": "array",
        "description": "{prefixItems: [{'type': 'integer'}]}",
    }

    draft07_tuple = {
        "type": "array",
        "items": [{"type": "integer"}, {"type": "boolean"}],
        "additionalItems": False,
    }
    assert transform_schema(draft07_tuple) == {
        "type": "array",
        "items": {
            "anyOf": [
                {"type": "integer"},
                {"type": "boolean"},
            ]
        },
        "description": "{additionalItems: False, items: [{'type': 'integer'}, {'type': 'boolean'}]}",
    }

    assert transform_schema({"type": "array", "items": False}) == {
        "type": "array",
        "description": "{items: False}",
    }


@pytest.mark.skipif(PYDANTIC_V1, reason="structured outputs not supported with pydantic v1")
def test_pydantic_tuple_schema() -> None:
    class Step(pydantic.BaseModel):
        action: str

    class Plan(pydantic.BaseModel):
        pair: tuple[Step, int]
        homogeneous: tuple[int, int]

    result = transform_schema(Plan)
    assert result["$defs"]["Step"] == {
        "type": "object",
        "title": "Step",
        "properties": {"action": {"type": "string", "title": "Action"}},
        "additionalProperties": False,
        "required": ["action"],
    }
    assert result["properties"]["pair"]["items"] == {
        "anyOf": [
            {"$ref": "#/$defs/Step"},
            {"type": "integer"},
        ]
    }
    assert result["properties"]["homogeneous"]["items"] == {"type": "integer"}


def test_string_schema_with_format_and_default():
    schema = {
        "type": "string",
        "format": "email",
        "default": "user@example.com",
        "description": "User email",
    }
    result = transform_schema(schema)
    assert result == snapshot(
        {
            "type": "string",
            "description": """\
User email

{default: user@example.com}\
""",
            "format": "email",
        }
    )


def test_string_schema_without_format():
    schema = {"type": "string"}
    result = transform_schema(schema)
    assert result == snapshot({"type": "string"})


def test_integer_schema_with_min_max_exclusive():
    schema = {
        "type": "integer",
        "minimum": 1,
        "maximum": 10,
        "exclusiveMinimum": 0,
        "exclusiveMaximum": 20,
        "description": "A number",
    }
    result = transform_schema(schema)
    assert result == snapshot(
        {
            "type": "integer",
            "description": """\
A number

{minimum: 1, maximum: 10, exclusiveMinimum: 0, exclusiveMaximum: 20}\
""",
        }
    )


def test_boolean_schema():
    schema = {"type": "boolean", "description": "A flag"}
    result = transform_schema(schema)
    assert result == snapshot({"type": "boolean", "description": "A flag"})


def test_null_schema():
    schema = {"type": "null"}
    result = transform_schema(schema)
    assert result == snapshot({"type": "null"})


def test_unsupported_type_asserts():
    schema = {"type": "unsupported"}
    with pytest.raises(AssertionError):
        transform_schema(schema)


def test_original_schema_not_mutated():
    original_schema = {
        "type": "object",
        "properties": {
            "name": {"type": "string", "default": "John"},
            "age": {"type": "integer", "minimum": 0},
        },
        "required": ["name"],
        "description": "Person object",
        "additionalProperties": True,
    }

    original_schema_backup = deepcopy(original_schema)

    transform_schema(original_schema)

    assert original_schema == original_schema_backup


@pytest.mark.skipif(PYDANTIC_V1, reason="structured outputs not supported with pydantic v1")
def test_output_format_schema_not_shared_between_calls():
    class Step(pydantic.BaseModel):
        choice: Literal["a", "b"]

    class Solution(pydantic.BaseModel):
        step: Step

    first: Any = to_json_output_format(Solution)["schema"]
    first["required"].append("extra")
    first["$defs"]["Step"]["properties"]["choice"]["enum"].append("c")

    second: Any = to_json_output_format(Solution)["schema"]
    assert second["required"] == ["step"]
    assert second["$defs"]["Step"]["properties"]["choice"]["enum"] == ["a", "b"]


@pytest.mark.skipif(PYDANTIC_V1, reason="structured outputs not supported with pydantic v1")
def test_model_schema_generated_once_and_not_shared_between_calls() -> None:
    generated = 0

    class Model(pydantic.BaseModel):
        choice: Literal["a", "b"]

        @classmethod
        @override
        def model_json_schema(cls, *args: Any, **kwargs: Any) -> dict[str, Any]:
            nonlocal generated
            generated += 1
            return super().model_json_schema(*args, **kwargs)

    first = transform_schema(Model)
    first["properties"]["choice"]["enum"].append("c")

    assert transform_schema(Model)["properties"]["choice"]["enum"] == ["a", "b"]
    assert generated == 1
