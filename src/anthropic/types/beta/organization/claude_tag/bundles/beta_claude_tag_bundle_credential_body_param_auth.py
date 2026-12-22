from typing_extensions import Literal

from ......_models import BaseModel

__all__ = ["BetaClaudeTagBundleCredentialBodyParamAuth"]


class BetaClaudeTagBundleCredentialBodyParamAuth(BaseModel):
    """A credential of the type `body_param`, which is managed in claude.ai."""

    type: Literal["body_param"]
