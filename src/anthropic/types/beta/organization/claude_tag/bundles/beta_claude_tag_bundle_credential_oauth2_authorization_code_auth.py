from typing_extensions import Literal

from ......_models import BaseModel

__all__ = ["BetaClaudeTagBundleCredentialOAuth2AuthorizationCodeAuth"]


class BetaClaudeTagBundleCredentialOAuth2AuthorizationCodeAuth(BaseModel):
    """
    A credential of the type `oauth2_authorization_code`, which is managed in claude.ai.
    """

    type: Literal["oauth2_authorization_code"]
