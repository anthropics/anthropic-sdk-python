from __future__ import annotations

from typing import Optional
from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaClaudeTagBundleCredentialGCPServiceAccountKeyAuthUpdateParam"]


class BetaClaudeTagBundleCredentialGCPServiceAccountKeyAuthUpdateParam(TypedDict, total=False):
    """
    Send an access token that Claude Tag gets with a Google Cloud service-account key. A field left out is unchanged.
    """

    type: Required[Literal["gcp_service_account_key"]]

    key: str
    """The JSON key file of a Google Cloud service account.

    Required when the update changes another field of `auth` or lets the credential
    match requests that it did not match before. Never returned.
    """

    scope: str
    """One or more OAuth scopes, separated by spaces."""

    subject: Optional[str]
    """The email address of the Google Workspace user to act as.

    Null acts as the service account.
    """
