from __future__ import annotations

from typing import Optional
from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaClaudeTagBundleCredentialGCPServiceAccountKeyAuthParam"]


class BetaClaudeTagBundleCredentialGCPServiceAccountKeyAuthParam(TypedDict, total=False):
    """
    Send an access token that Claude Tag gets with a Google Cloud service-account key.
    """

    key: Required[str]
    """The JSON key file of a Google Cloud service account. Never returned."""

    scope: Required[str]
    """One or more OAuth scopes, separated by spaces."""

    type: Required[Literal["gcp_service_account_key"]]

    subject: Optional[str]
    """The email address of the Google Workspace user to act as.

    Null acts as the service account.
    """
