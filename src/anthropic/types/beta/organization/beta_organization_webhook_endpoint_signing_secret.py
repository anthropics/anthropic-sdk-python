from typing_extensions import Annotated

from ...._models import BaseModel, Sensitive

__all__ = ["BetaOrganizationWebhookEndpointSigningSecret"]


class BetaOrganizationWebhookEndpointSigningSecret(BaseModel):
    """An organization webhook endpoint's new signing secret."""

    signing_secret: Annotated[str, Sensitive()]
    """The new signing secret.

    Deliveries are signed with it from now on, and no other response returns it.
    """
