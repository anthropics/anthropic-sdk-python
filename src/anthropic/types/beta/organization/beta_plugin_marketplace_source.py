from typing_extensions import Literal, TypeAlias

__all__ = ["BetaPluginMarketplaceSource"]

BetaPluginMarketplaceSource: TypeAlias = Literal["directory", "github", "gitlab", "manual", "public_git"]
