from typing_extensions import Literal

from ......_models import BaseModel

__all__ = ["BetaClaudeTagBundleCredentialAWSSigV4Auth"]


class BetaClaudeTagBundleCredentialAWSSigV4Auth(BaseModel):
    """A credential of the type `aws_sigv4`, which is managed in claude.ai."""

    type: Literal["aws_sigv4"]
