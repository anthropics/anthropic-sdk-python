from typing_extensions import Literal, TypeAlias

__all__ = ["BetaConnectorRequestStatus"]

BetaConnectorRequestStatus: TypeAlias = Literal["approved", "denied", "pending"]
