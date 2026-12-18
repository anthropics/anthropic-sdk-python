from typing import List
from datetime import datetime
from typing_extensions import Literal, Annotated

from ...._models import BaseModel, Sensitive
from .beta_organization_webhook_endpoint_state import BetaOrganizationWebhookEndpointState

__all__ = ["BetaNewOrganizationWebhookEndpoint"]


class BetaNewOrganizationWebhookEndpoint(BaseModel):
    """A new organization webhook endpoint, with its signing secret."""

    id: str
    """ID of the webhook endpoint."""

    created_at: datetime
    """When the endpoint was created, in RFC 3339 format."""

    description: str
    """Notes about the endpoint. An empty string when none were given."""

    disabled_reason: str
    """Why Anthropic disabled the endpoint automatically.

    An empty string when the endpoint is enabled, or when you disabled it.
    """

    enabled_events: List[
        Literal[
            "external_key.failed",
            "external_key.recovered",
            "external_storage.failed",
            "external_storage.recovered",
            "user_profile.enforcement_action_opened",
            "user_profile.enforcement_action_resolved",
            "user_profile.program_status_updated",
        ]
    ]
    """The event types delivered to the endpoint."""

    name: str
    """A short label for the endpoint. An empty string when none was given."""

    signing_secret: Annotated[str, Sensitive()]
    """The secret Anthropic signs deliveries to the endpoint with (prefix `whsec_`).

    No other response returns it, so store it now. To replace it, regenerate the
    signing secret.
    """

    state: BetaOrganizationWebhookEndpointState
    """Whether deliveries are sent to the endpoint."""

    updated_at: datetime
    """When the endpoint was last changed, in RFC 3339 format."""

    url: Annotated[str, Sensitive()]
    """The HTTPS URL that deliveries are sent to."""
