perf(structured outputs): generate a model's JSON schema once in `transform_schema()`

A model whose JSON schema changes after it is first passed to `transform_schema()` keeps its first schema, as it already does with `parse()` and `stream()`. Pass `Model.model_json_schema()` instead to generate the schema on every call.
