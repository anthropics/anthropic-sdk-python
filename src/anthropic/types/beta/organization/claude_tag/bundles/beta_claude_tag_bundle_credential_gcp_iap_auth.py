from typing_extensions import Literal

from ......_models import BaseModel

__all__ = ["BetaClaudeTagBundleCredentialGCPIAPAuth"]


class BetaClaudeTagBundleCredentialGCPIAPAuth(BaseModel):
    """A credential of the type `gcp_iap`, which is managed in claude.ai."""

    type: Literal["gcp_iap"]
