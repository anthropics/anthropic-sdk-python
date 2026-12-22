from typing_extensions import Literal

from ......_models import BaseModel

__all__ = ["BetaClaudeTagBundleCredentialOAuth2ClientCredentialsAuth"]


class BetaClaudeTagBundleCredentialOAuth2ClientCredentialsAuth(BaseModel):
    """
    A credential of the type `oauth2_client_credentials`, which is managed in claude.ai.
    """

    type: Literal["oauth2_client_credentials"]
