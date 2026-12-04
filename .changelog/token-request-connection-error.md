fix(client): raise APIConnectionError when a token request loses its connection

A connection that fails while the SDK gets a token or credentials now raises `APIConnectionError`, with the original error as its cause, and the request is retried as after any other connection error. This covers Google Cloud and Vertex, AWS and Bedrock, workload identity federation and saved logins.

Code that catches a `google-auth` or `botocore` error for a lost connection should catch `APIConnectionError` instead. `except WorkloadIdentityError` still catches what it caught before.
