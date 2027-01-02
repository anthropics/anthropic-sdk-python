from typing import Optional
from typing_extensions import Literal

from ......_models import BaseModel

__all__ = ["BetaClaudeTagBundleCredentialGCPServiceAccountKeyAuth"]


class BetaClaudeTagBundleCredentialGCPServiceAccountKeyAuth(BaseModel):
    """An access token that Claude Tag gets with a Google Cloud service-account key."""

    scope: str
    """The scope of its access tokens."""

    subject: Optional[str] = None
    """The email address of the Google Workspace user it acts as.

    Null when it acts as the service account.
    """

    type: Literal["gcp_service_account_key"]
