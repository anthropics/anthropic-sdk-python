fix(client): raise APIConnectionError when a connection drops while a response is read

A connection that fails while the body of a `.with_streaming_response` or raw response is read used to raise the HTTP library's own error, such as `httpx2.ReadError`.
It now raises `anthropic.APIConnectionError`, or its subclass `anthropic.APITimeoutError` for a timeout, with the original error as its `__cause__`. Both are also an `anthropic.APIError`.
Code that catches `httpx2` errors around these reads should catch `anthropic.APIConnectionError` instead.
If the connection drops while an error response's body is read, the client now raises the error for its status code.
An error that your own code raises while a stream is read, such as in a wrapper around the response's body, is no longer turned into `APIConnectionError`.
