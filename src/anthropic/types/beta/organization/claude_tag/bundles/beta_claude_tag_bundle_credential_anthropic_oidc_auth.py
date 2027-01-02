from typing_extensions import Literal

from ......_models import BaseModel

__all__ = ["BetaClaudeTagBundleCredentialAnthropicOIDCAuth"]


class BetaClaudeTagBundleCredentialAnthropicOIDCAuth(BaseModel):
    """A credential of the type `anthropic_oidc`, which is managed in claude.ai."""

    type: Literal["anthropic_oidc"]
