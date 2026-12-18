from __future__ import annotations

import re

from .._models import FinalRequestOptions
from .._exceptions import AnthropicError

UNSUPPORTED_ENDPOINTS: dict[str, list[str]] = {
    "AWS": [],
    "Google Cloud": [
        "get /v1/organizations/academy/enrollments",
    ],
}


def reject_unsupported_endpoint(options: FinalRequestOptions, platform: str) -> None:
    """Raise an error for an endpoint that the client for `platform` doesn't offer."""
    path = options.url.partition("?")[0]
    for endpoint in UNSUPPORTED_ENDPOINTS[platform]:
        method, template = endpoint.split(" ")
        if method == options.method.lower() and re.fullmatch(re.sub(r"{[^}]+}", "[^/]+", template), path):
            raise AnthropicError(f"`{method.upper()} {template}` is not supported in the {platform} client.")
