from typing import Union
from typing_extensions import Annotated, TypeAlias

from ...._models import UnionDiscriminator
from .beta_connector_api_actor import BetaConnectorAPIActor
from .beta_connector_user_actor import BetaConnectorUserActor

__all__ = ["BetaConnectorRequestResolvedBy"]

BetaConnectorRequestResolvedBy: TypeAlias = Annotated[
    Union[BetaConnectorUserActor, BetaConnectorAPIActor], UnionDiscriminator("type")
]
