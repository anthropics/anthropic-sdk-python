from typing import Union
from typing_extensions import Annotated, TypeAlias

from ...._models import UnionDiscriminator
from .beta_ip_allowlist_enforcement_enabled import BetaIPAllowlistEnforcementEnabled
from .beta_ip_allowlist_enforcement_disabled import BetaIPAllowlistEnforcementDisabled

__all__ = ["BetaIPAllowlistEnforcement"]

BetaIPAllowlistEnforcement: TypeAlias = Annotated[
    Union[BetaIPAllowlistEnforcementEnabled, BetaIPAllowlistEnforcementDisabled], UnionDiscriminator("type")
]
