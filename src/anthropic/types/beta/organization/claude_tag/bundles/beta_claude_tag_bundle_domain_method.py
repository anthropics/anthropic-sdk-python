from typing_extensions import Literal, TypeAlias

__all__ = ["BetaClaudeTagBundleDomainMethod"]

BetaClaudeTagBundleDomainMethod: TypeAlias = Literal["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
"""An HTTP method."""
