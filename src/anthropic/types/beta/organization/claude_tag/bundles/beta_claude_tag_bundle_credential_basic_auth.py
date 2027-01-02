from typing_extensions import Literal

from ......_models import BaseModel

__all__ = ["BetaClaudeTagBundleCredentialBasicAuth"]


class BetaClaudeTagBundleCredentialBasicAuth(BaseModel):
    """The credential sends a username and password by HTTP Basic authentication.

    Neither is returned.
    """

    type: Literal["basic"]
