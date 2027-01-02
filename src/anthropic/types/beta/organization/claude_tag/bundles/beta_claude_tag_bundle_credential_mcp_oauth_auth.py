from typing_extensions import Literal

from ......_models import BaseModel

__all__ = ["BetaClaudeTagBundleCredentialMCPOAuthAuth"]


class BetaClaudeTagBundleCredentialMCPOAuthAuth(BaseModel):
    """A credential of the type `mcp_oauth`, which is managed in claude.ai."""

    type: Literal["mcp_oauth"]
