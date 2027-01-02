from typing_extensions import Literal, TypeAlias

__all__ = ["PluginMarketplaceSource"]

PluginMarketplaceSource: TypeAlias = Literal["directory", "github", "gitlab", "manual", "public_git"]
