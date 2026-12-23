from ......_models import BaseModel

__all__ = ["BetaClaudeTagBundleCredentialHeader"]


class BetaClaudeTagBundleCredentialHeader(BaseModel):
    """A header a credential sends."""

    name: str
    """The header's name."""
