fix(tools): give the model the error's whole message when the API refuses a tool's result

The session tool runner's error result now ends with the error's `message`, which has the status, the API's own message, the error code, the request ID, the path, the type and the details.
