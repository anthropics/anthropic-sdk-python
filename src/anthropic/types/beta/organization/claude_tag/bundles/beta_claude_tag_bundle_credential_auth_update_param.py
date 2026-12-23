from __future__ import annotations

from typing import Union
from typing_extensions import TypeAlias

from .beta_claude_tag_bundle_credential_basic_auth_param import BetaClaudeTagBundleCredentialBasicAuthParam
from .beta_claude_tag_bundle_credential_bearer_auth_param import BetaClaudeTagBundleCredentialBearerAuthParam
from .beta_claude_tag_bundle_credential_oauth2_jwt_bearer_auth_update_param import (
    BetaClaudeTagBundleCredentialOAuth2JWTBearerAuthUpdateParam,
)
from .beta_claude_tag_bundle_credential_gcp_service_account_key_auth_update_param import (
    BetaClaudeTagBundleCredentialGCPServiceAccountKeyAuthUpdateParam,
)

__all__ = ["BetaClaudeTagBundleCredentialAuthUpdateParam"]

BetaClaudeTagBundleCredentialAuthUpdateParam: TypeAlias = Union[
    BetaClaudeTagBundleCredentialBearerAuthParam,
    BetaClaudeTagBundleCredentialBasicAuthParam,
    BetaClaudeTagBundleCredentialGCPServiceAccountKeyAuthUpdateParam,
    BetaClaudeTagBundleCredentialOAuth2JWTBearerAuthUpdateParam,
]
"""How the credential authenticates."""
