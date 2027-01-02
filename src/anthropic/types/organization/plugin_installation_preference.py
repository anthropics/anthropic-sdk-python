from typing_extensions import Literal, TypeAlias

__all__ = ["PluginInstallationPreference"]

PluginInstallationPreference: TypeAlias = Literal["auto_install", "available", "not_available", "required"]
