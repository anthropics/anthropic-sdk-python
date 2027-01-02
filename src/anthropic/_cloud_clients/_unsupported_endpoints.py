from __future__ import annotations

from .._models import FinalRequestOptions
from .._exceptions import AnthropicError

UNSUPPORTED_ENDPOINTS: dict[str, list[str]] = {
    "Bedrock": [
        "delete /v1/messages/batches/{message_batch_id}",
        "get /v1/messages/batches",
        "get /v1/messages/batches/{message_batch_id}",
        "get /v1/messages/batches/{message_batch_id}/results",
        "post /v1/messages/batches",
        "post /v1/messages/batches/{message_batch_id}/cancel",
    ],
    "Bedrock Mantle": [
        "delete /v1/messages/batches/{message_batch_id}",
        "get /v1/messages/batches",
        "get /v1/messages/batches/{message_batch_id}",
        "get /v1/messages/batches/{message_batch_id}/results",
        "post /v1/messages/batches",
        "post /v1/messages/batches/{message_batch_id}/cancel",
    ],
    "Vertex": [
        "delete /v1/messages/batches/{message_batch_id}",
        "get /v1/messages/batches",
        "get /v1/messages/batches/{message_batch_id}",
        "get /v1/messages/batches/{message_batch_id}/results",
        "post /v1/messages/batches",
        "post /v1/messages/batches/{message_batch_id}/cancel",
    ],
    "AWS": [
        "post /v1/user_profiles/{user_profile_id}/action_urls",
    ],
}


def reject_unsupported_endpoint(options: FinalRequestOptions, platform: str) -> None:
    """Raise an error for a method that calls an endpoint that the client for `platform` doesn't offer.

    A raw request, such as `client.post("/v1/...")`, has no `span_route`, so it's always sent.
    """
    if f"{options.method.lower()} {options.span_route}" in UNSUPPORTED_ENDPOINTS[platform]:
        endpoint = f"{options.method.upper()} {options.span_route}"
        raise AnthropicError(f"`{endpoint}` is not supported in the {platform} client.")
