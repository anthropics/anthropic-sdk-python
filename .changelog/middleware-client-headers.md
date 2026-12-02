fix(client): show middleware the client's default headers, including credentials

`APIRequest.headers` now holds the SDK's headers, `default_headers` and credentials such as the `authorization` header built from `api_key` or `auth_token`, under the headers of the call. The client's header names are lowercase, and the call's keep their casing. Middleware that logs `request.headers` should redact credentials, matching names without regard to case.

Middleware that writes `{"x-team": "mine", **request.headers}` now sends the client's `x-team`, if it has one. Put your header after `**request.headers` to override it.

Middleware that only sets `authorization` when it's missing now keeps the client's key, and checks for a missing `authorization` header now pass. A case-sensitive check for `Authorization` still finds it missing. Don't forward `request.headers` to another client, because it now includes this client's key.

Middleware can now remove `anthropic-workspace-id` and `anthropic-user-profile-id` by setting them to `omit`.

On Bedrock, an `anthropic-beta` value in `default_headers` is sent as `anthropic_beta` when the client has middleware, and spaces around the values are trimmed.
