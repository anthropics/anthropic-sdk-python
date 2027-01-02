from typing import Union
from typing_extensions import Annotated, TypeAlias

from ..._models import UnionDiscriminator
from .beta_resumption_unavailable import BetaResumptionUnavailable
from .beta_resumption_available_on_other_model import BetaResumptionAvailableOnOtherModel

__all__ = ["BetaRefusalStopDetailsResumption"]

BetaRefusalStopDetailsResumption: TypeAlias = Annotated[
    Union[BetaResumptionAvailableOnOtherModel, BetaResumptionUnavailable], UnionDiscriminator("type")
]
