from typing_extensions import Literal, TypeAlias

__all__ = ["BetaPluginInstallationPreference"]

BetaPluginInstallationPreference: TypeAlias = Literal["auto_install", "available", "not_available", "required"]
