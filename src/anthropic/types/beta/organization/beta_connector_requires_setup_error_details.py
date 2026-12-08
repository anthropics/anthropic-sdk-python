from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaConnectorRequiresSetupErrorDetails"]


class BetaConnectorRequiresSetupErrorDetails(BaseModel):
    """
    Enabling the connector needs input that only claude.ai's settings can take, so it cannot be enabled through this API. An owner who enables it in claude.ai approves the Connector Request.
    """

    error_code: Literal["connector_requires_setup"]

    setup: Literal[
        "install_settings", "oauth_client", "organization_url", "owner_account", "publisher_confirmation", "url_choice"
    ]
    """
    The input the connector needs: `url_choice`, a choice of URL;
    `organization_url`, an organization-specific URL; `oauth_client`, the
    organization's own OAuth client; `install_settings`, a choice of sign-in method
    or other install settings; `publisher_confirmation`, an owner's confirmation of
    its unverified publisher; `owner_account`, a signed-in owner's account. Values
    may be added, and any value means that an owner must enable the connector in
    claude.ai.
    """
