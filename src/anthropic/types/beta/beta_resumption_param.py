from __future__ import annotations

from typing import Union
from typing_extensions import TypeAlias

from .beta_resumption_enabled_param import BetaResumptionEnabledParam
from .beta_resumption_disabled_param import BetaResumptionDisabledParam

__all__ = ["BetaResumptionParam"]

BetaResumptionParam: TypeAlias = Union[BetaResumptionEnabledParam, BetaResumptionDisabledParam]
