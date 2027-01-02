from typing import List
from typing_extensions import Literal

from ......_models import BaseModel
from .beta_claude_tag_bundle_credential_header import BetaClaudeTagBundleCredentialHeader

__all__ = ["BetaClaudeTagBundleCredentialBearerAuth"]


class BetaClaudeTagBundleCredentialBearerAuth(BaseModel):
    """The credential sends fixed headers."""

    headers: List[BetaClaudeTagBundleCredentialHeader]
    """The headers it sends. Their values are never returned."""

    type: Literal["bearer"]
