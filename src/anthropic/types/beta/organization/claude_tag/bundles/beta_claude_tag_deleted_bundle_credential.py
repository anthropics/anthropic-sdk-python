from typing_extensions import Literal

from ......_models import BaseModel

__all__ = ["BetaClaudeTagDeletedBundleCredential"]


class BetaClaudeTagDeletedBundleCredential(BaseModel):
    """Confirms that a credential was deleted."""

    bundle_credential_id: str
    """The identifier the credential had."""

    type: Literal["bundle_credential_deleted"]
