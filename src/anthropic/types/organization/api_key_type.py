from typing_extensions import Literal, TypeAlias

__all__ = ["APIKeyType"]

APIKeyType: TypeAlias = Literal["legacy_admin", "legacy_workspace", "service_account", "user"]
"""Type of an API key."""
