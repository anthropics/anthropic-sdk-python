from typing_extensions import Literal

from ...._exceptions import PermissionDeniedError
from .beta_claude_tag_credentials_not_enabled_error_details import BetaClaudeTagCredentialsNotEnabledErrorDetails

__all__ = ["BetaClaudeTagCredentialsNotEnabledError"]


class BetaClaudeTagCredentialsNotEnabledError(PermissionDeniedError):
    """Bundle Credentials are not enabled for the organization.

    An organization owner can delete the credential in claude.ai.
    """

    error_code: Literal["claude_tag_credentials_not_enabled"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaClaudeTagCredentialsNotEnabledErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
