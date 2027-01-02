from typing import Union
from typing_extensions import Annotated, TypeAlias

from ......_models import UnionDiscriminator
from .beta_claude_tag_bundle_credential_basic_auth import BetaClaudeTagBundleCredentialBasicAuth
from .beta_claude_tag_bundle_credential_bearer_auth import BetaClaudeTagBundleCredentialBearerAuth
from .beta_claude_tag_bundle_credential_gcp_iap_auth import BetaClaudeTagBundleCredentialGCPIAPAuth
from .beta_claude_tag_bundle_credential_aws_sigv4_auth import BetaClaudeTagBundleCredentialAWSSigV4Auth
from .beta_claude_tag_bundle_credential_mcp_oauth_auth import BetaClaudeTagBundleCredentialMCPOAuthAuth
from .beta_claude_tag_bundle_credential_body_param_auth import BetaClaudeTagBundleCredentialBodyParamAuth
from .beta_claude_tag_bundle_credential_anthropic_oidc_auth import BetaClaudeTagBundleCredentialAnthropicOIDCAuth
from .beta_claude_tag_bundle_credential_oauth2_jwt_bearer_auth import BetaClaudeTagBundleCredentialOAuth2JWTBearerAuth
from .beta_claude_tag_bundle_credential_gcp_service_account_key_auth import (
    BetaClaudeTagBundleCredentialGCPServiceAccountKeyAuth,
)
from .beta_claude_tag_bundle_credential_oauth2_authorization_code_auth import (
    BetaClaudeTagBundleCredentialOAuth2AuthorizationCodeAuth,
)
from .beta_claude_tag_bundle_credential_oauth2_client_credentials_auth import (
    BetaClaudeTagBundleCredentialOAuth2ClientCredentialsAuth,
)

__all__ = ["BetaClaudeTagBundleCredentialAuth"]

BetaClaudeTagBundleCredentialAuth: TypeAlias = Annotated[
    Union[
        BetaClaudeTagBundleCredentialBearerAuth,
        BetaClaudeTagBundleCredentialBasicAuth,
        BetaClaudeTagBundleCredentialAnthropicOIDCAuth,
        BetaClaudeTagBundleCredentialAWSSigV4Auth,
        BetaClaudeTagBundleCredentialBodyParamAuth,
        BetaClaudeTagBundleCredentialGCPServiceAccountKeyAuth,
        BetaClaudeTagBundleCredentialMCPOAuthAuth,
        BetaClaudeTagBundleCredentialOAuth2AuthorizationCodeAuth,
        BetaClaudeTagBundleCredentialOAuth2ClientCredentialsAuth,
        BetaClaudeTagBundleCredentialOAuth2JWTBearerAuth,
        BetaClaudeTagBundleCredentialGCPIAPAuth,
    ],
    UnionDiscriminator("type"),
]
"""How a credential authenticates.

A response can have a type that is not listed here.
"""
