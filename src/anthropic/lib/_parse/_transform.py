from __future__ import annotations

import inspect
from typing import Any, Union, Literal, Mapping, TypeVar, Optional, cast
from typing_extensions import assert_never

import pydantic

from ..._types import Omit
from ..._utils import is_list, is_given, lru_cache
from ..._models import TypeAdapter
from ..._exceptions import AnthropicError
from ...types.beta.beta_output_config_param import BetaOutputConfigParam
from ...types.beta.beta_json_output_format_param import BetaJSONOutputFormatParam

_T = TypeVar("_T")


def validate_output_config_conflict(output_config: Union[BetaOutputConfigParam, Omit], output_format: object) -> None:
    """Reject a call that passes both `output_format` and `output_config.format`."""
    if is_given(output_format) and output_format is not None and is_given(output_config):
        if "format" in output_config and output_config["format"] is not None:
            raise AnthropicError(
                "Both output_format and output_config.format were provided. "
                "Please use only output_config.format (output_format is deprecated).",
            )


def to_json_output_format(output_format: type[_T]) -> BetaJSONOutputFormatParam:
    """The `output_config.format` param that asks for replies matching `output_format`'s JSON schema."""
    if isinstance(output_format, (str, Mapping)):
        raise TypeError("`output_format` must be a type; pass a schema dict as `output_config={'format': ...}` instead")
    adapted_type: TypeAdapter[_T] = TypeAdapter(output_format)
    try:
        schema = transformed_json_schema(adapted_type)
    except pydantic.errors.PydanticSchemaGenerationError as e:
        raise TypeError(
            "Could not generate JSON schema for the given `output_format` type. "
            "Use a type that works with `pydantic.TypeAdapter`"
        ) from e
    return {"type": "json_schema", "schema": schema}


def merge_output_config(
    output_config: Union[BetaOutputConfigParam, Omit], output_format: Union[BetaJSONOutputFormatParam, Omit]
) -> Union[BetaOutputConfigParam, Omit]:
    """`output_config` with `output_format` as its `format`, when given."""
    if not is_given(output_format):
        return output_config
    if is_given(output_config):
        return {**output_config, "format": output_format}
    return {"format": output_format}


SupportedTypes = Literal[
    "object",
    "array",
    "string",
    "integer",
    "number",
    "boolean",
    "null",
]

SupportedStringFormats = {
    "date-time",
    "time",
    "date",
    "duration",
    "email",
    "hostname",
    "uri",
    "ipv4",
    "ipv6",
    "uuid",
}


def get_transformed_string(
    schema: dict[str, Any],
) -> dict[str, Any]:
    """Transforms a JSON schema of type string to ensure it conforms to the API's expectations.

    Specifically, it ensures that if the schema is of type "string" and does not already
    specify a "format", it sets the format to "text".

    Args:
        schema: The original JSON schema.

    Returns:
        The transformed JSON schema.
    """
    if schema.get("type") == "string" and "format" not in schema:
        schema["format"] = "text"
    return schema


@lru_cache(maxsize=512)
def cached_json_schema(adapter: pydantic.TypeAdapter[Any]) -> dict[str, Any]:
    """`adapter.json_schema()`, cached. Callers share the dict, so `transform_schema()` copies from it."""
    return adapter.json_schema()


@lru_cache(maxsize=512)
def cached_transformed_json_schema(adapter: pydantic.TypeAdapter[Any]) -> dict[str, Any]:
    """`transform_schema(cached_json_schema(adapter))`, cached. Only `transformed_json_schema()` may hold the dict."""
    return transform_schema(cached_json_schema(adapter))


def transformed_json_schema(adapter: pydantic.TypeAdapter[Any]) -> dict[str, Any]:
    """The caller's own copy of `transform_schema(adapter.json_schema())`, which runs once per adapter."""
    return copy_containers(cached_transformed_json_schema(adapter))


def copy_containers(value: Any) -> Any:
    """`value` with every dict and list in it copied. Any other value is shared."""
    if value.__class__ is dict:
        return {key: copy_containers(item) for key, item in value.items()}
    if value.__class__ is list:
        return [copy_containers(item) for item in value]
    return value


@lru_cache(maxsize=512)
def cached_model_json_schema(model: type[pydantic.BaseModel]) -> dict[str, Any]:
    """`model.model_json_schema()`, cached and shared like `cached_json_schema()`."""
    return model.model_json_schema()


def transform_schema(
    json_schema: type[pydantic.BaseModel] | dict[str, Any],
) -> dict[str, Any]:
    """
    Transforms a JSON schema to ensure it conforms to the API's expectations.

    A pydantic model's JSON schema is generated the first time the model is passed and reused after that.
    Pass `Model.model_json_schema()` instead to generate it on every call.

    Args:
        json_schema (Dict[str, Any]): The original JSON schema.

    Returns:
        The transformed JSON schema.

    Examples:
        >>> transform_schema(
        ...     {
        ...         "type": "integer",
        ...         "minimum": 1,
        ...         "maximum": 10,
        ...         "description": "A number",
        ...     }
        ... )
        {'type': 'integer', 'description': 'A number\n\n{minimum: 1, maximum: 10}'}
    """
    if inspect.isclass(json_schema) and issubclass(json_schema, pydantic.BaseModel):  # pyright: ignore[reportUnnecessaryIsInstance]
        json_schema = cached_model_json_schema(json_schema)

    strict_schema: dict[str, Any] = {}
    json_schema = {**json_schema}

    # $defs must be processed before the $ref early-return below, so that a
    # root-level `{"$ref": "#/$defs/X", "$defs": {...}}` (valid JSON Schema,
    # and what pydantic RootModel emits) keeps its definitions.
    defs = json_schema.pop("$defs", None)
    if defs is not None:
        strict_defs: dict[str, Any] = {}
        strict_schema["$defs"] = strict_defs

        for name, schema in defs.items():
            strict_defs[name] = transform_schema(schema)

    ref = json_schema.pop("$ref", None)
    if ref is not None:
        strict_schema["$ref"] = ref
        description = json_schema.pop("description", None)
        if description is not None:
            strict_schema["description"] = description
        return strict_schema

    type_: Optional[SupportedTypes] = json_schema.pop("type", None)
    any_of = json_schema.pop("anyOf", None)
    one_of = json_schema.pop("oneOf", None)
    all_of = json_schema.pop("allOf", None)

    enum = json_schema.get("enum")
    if is_list(enum) and enum and all(is_primitive(value) for value in enum):
        strict_schema["enum"] = list(json_schema.pop("enum"))

    if "const" in json_schema and is_primitive(json_schema["const"]):
        strict_schema["const"] = json_schema.pop("const")

    has_literals = "enum" in strict_schema or "const" in strict_schema
    if has_literals:
        type_ = None

    if is_list(any_of):
        strict_schema["anyOf"] = [transform_schema(cast("dict[str, Any]", variant)) for variant in any_of]
    elif is_list(one_of):
        strict_schema["anyOf"] = [transform_schema(cast("dict[str, Any]", variant)) for variant in one_of]
    elif is_list(all_of):
        strict_schema["allOf"] = [transform_schema(cast("dict[str, Any]", variant)) for variant in all_of]
    elif not has_literals:
        if type_ is None:
            raise ValueError(
                "Schema must have a 'type', 'anyOf', 'oneOf', or 'allOf' field, "
                "or a 'const' or non-empty 'enum' of strings, numbers, booleans, or null."
            )

        strict_schema["type"] = type_

    description = json_schema.pop("description", None)
    if description is not None:
        strict_schema["description"] = description

    title = json_schema.pop("title", None)
    if title is not None:
        strict_schema["title"] = title

    if type_ == "object":
        strict_schema["properties"] = {
            key: transform_schema(prop_schema) for key, prop_schema in json_schema.pop("properties", {}).items()
        }
        json_schema.pop("additionalProperties", None)
        strict_schema["additionalProperties"] = False

        required = json_schema.pop("required", None)
        if required is not None:
            strict_schema["required"] = list(required) if is_list(required) else required

    elif type_ == "string":
        format = json_schema.pop("format", None)
        if format and format in SupportedStringFormats:
            strict_schema["format"] = format
        elif format:
            # add it back so its treated as an extra property and appended to the description
            json_schema["format"] = format
    elif type_ == "array":
        items = json_schema.pop("items", None)
        prefix_items = json_schema.get("prefixItems")
        if not is_list(prefix_items) and is_list(items):
            # Draft-07 tuple form: a list of `items` schemas is positional.
            prefix_items = items
            items = None

        if is_list(prefix_items) and prefix_items:
            # Strict schemas have no `prefixItems`, so the positional and tail
            # schemas are lowered into `items`. That is looser than the
            # original tuple, but every instance it allows stays valid.
            allowed: Optional[list[dict[str, Any]]] = [
                transform_schema(cast("dict[str, Any]", schema)) for schema in prefix_items
            ]
            max_items = json_schema.get("maxItems")
            is_closed = items is False or (isinstance(max_items, int) and max_items <= len(prefix_items))

            if not is_closed:
                if isinstance(items, dict):
                    allowed.append(transform_schema(cast("dict[str, Any]", items)))
                elif items is True or items is None:
                    # The tail after `prefixItems` is unconstrained; any `items`
                    # schema here would wrongly constrain the positional slots.
                    allowed = None

            if allowed is not None:
                unique: list[dict[str, Any]] = []
                for schema in allowed:
                    if schema not in unique:
                        unique.append(schema)
                strict_schema["items"] = unique[0] if len(unique) == 1 else {"anyOf": unique}

            # Positional constraints stay in the description so the model sees them.
            json_schema["prefixItems"] = prefix_items
            if isinstance(items, bool):
                json_schema["items"] = items
        elif isinstance(items, dict):
            strict_schema["items"] = transform_schema(cast("dict[str, Any]", items))
        elif isinstance(items, bool):
            json_schema["items"] = items

        min_items = json_schema.pop("minItems", None)
        if min_items is not None and min_items == 0 or min_items == 1:
            strict_schema["minItems"] = min_items
        elif min_items is not None:
            # add it back so its treated as an extra property and appended to the description
            json_schema["minItems"] = min_items

    elif type_ == "boolean" or type_ == "integer" or type_ == "number" or type_ == "null" or type_ is None:
        pass
    else:
        assert_never(type_)

    # if there are any propes leftover then they aren't supported, so we add them to the description
    # so that the model *might* follow them.
    if json_schema:
        description = strict_schema.get("description")
        strict_schema["description"] = (
            (description + "\n\n" if description is not None else "")
            + "{"
            + ", ".join(f"{key}: {value}" for key, value in json_schema.items())
            + "}"
        )

    return strict_schema


def is_primitive(value: object) -> bool:
    return value is None or isinstance(value, (str, int, float, bool))
