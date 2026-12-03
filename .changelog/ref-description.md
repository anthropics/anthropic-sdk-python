fix(parse): keep a field description that sits beside a `$ref`

An enum or nested-model field written as `Field(description="...")` now keeps its description in the schema that `transform_schema()` returns, and so in the `output_config.format` of every method that takes a type as `output_format`. So does the docstring of a `RootModel` over an enum or a model. What is sent for such a type changes, so answers can change, and the change invalidates any prompt cache for that conversation thread.

The SDK now sends these descriptions, so the API can reject one schema that it accepted before: a hand-written schema, passed through `transform_schema()`, whose `allOf` members give one property the same `$ref` but different descriptions. Use the same description in each member.
