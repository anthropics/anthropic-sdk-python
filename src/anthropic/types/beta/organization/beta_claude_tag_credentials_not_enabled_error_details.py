from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaClaudeTagCredentialsNotEnabledErrorDetails"]


class BetaClaudeTagCredentialsNotEnabledErrorDetails(BaseModel):
    """Bundle Credentials are not enabled for the organization.

    An organization owner can delete the credential in claude.ai.
    """

    error_code: Literal["claude_tag_credentials_not_enabled"]
