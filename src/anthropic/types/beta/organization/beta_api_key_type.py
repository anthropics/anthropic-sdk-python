from typing_extensions import Literal, TypeAlias

__all__ = ["BetaAPIKeyType"]

BetaAPIKeyType: TypeAlias = Literal["legacy_admin", "legacy_workspace", "service_account", "user"]
"""Type of an API key."""
