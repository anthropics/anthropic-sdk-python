from typing import Union
from typing_extensions import Annotated, TypeAlias

from ..._models import UnionDiscriminator
from .beta_resumption_available import BetaResumptionAvailable
from .beta_resumption_unavailable import BetaResumptionUnavailable

__all__ = ["BetaStopDetailsResumption"]

BetaStopDetailsResumption: TypeAlias = Annotated[
    Union[BetaResumptionAvailable, BetaResumptionUnavailable], UnionDiscriminator("type")
]
