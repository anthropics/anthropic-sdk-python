from typing import Union
from typing_extensions import Annotated, TypeAlias

from ...._models import UnionDiscriminator
from .beta_plugin_target_rbac_group import BetaPluginTargetRBACGroup
from .beta_plugin_target_organization import BetaPluginTargetOrganization
from .beta_plugin_target_organization_member import BetaPluginTargetOrganizationMember

__all__ = ["BetaPluginShareTarget"]

BetaPluginShareTarget: TypeAlias = Annotated[
    Union[BetaPluginTargetOrganization, BetaPluginTargetRBACGroup, BetaPluginTargetOrganizationMember],
    UnionDiscriminator("type"),
]
