from typing_extensions import Literal, TypeAlias

__all__ = ["PluginReach"]

PluginReach: TypeAlias = Literal["contained", "privileged", "remote"]
