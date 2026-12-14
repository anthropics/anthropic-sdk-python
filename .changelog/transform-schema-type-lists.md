fix(parsing): accept a JSON schema whose `type` is a list of types

`transform_schema()`, and so `messages.parse()` and `output_format`, raised `AssertionError` on a schema such as `{"type": ["string", "null"]}`. The list is now sent as written, and the schema's other keywords are handled as they are for each type in the list. A type name the SDK doesn't know is also sent as written, for the API to reject, where it used to raise `AssertionError`.
