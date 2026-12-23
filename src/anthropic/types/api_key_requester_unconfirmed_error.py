from typing_extensions import Literal

from .._exceptions import PermissionDeniedError
from .api_key_requester_unconfirmed_error_details import APIKeyRequesterUnconfirmedErrorDetails

__all__ = ["APIKeyRequesterUnconfirmedError"]


class APIKeyRequesterUnconfirmedError(PermissionDeniedError):
    """
    The API could not confirm that this request came from your organization, so it refused a change to an API key. If you were updating an API key, the key did not change. If you were archiving a service account, it is archived, but some of its API keys are not. If you were removing a user, they are still a member, but they may be signed out and some of their API keys may be turned off. It is safe to send the same request again. If the error continues, contact Anthropic support and give them the `request_id` from this response.
    """

    error_code: Literal["api_key_requester_unconfirmed"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: APIKeyRequesterUnconfirmedErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
