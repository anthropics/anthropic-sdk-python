from typing import Union
from typing_extensions import Annotated, TypeAlias

from ..._models import UnionDiscriminator
from .plugin_target_rbac_group import PluginTargetRBACGroup
from .plugin_target_organization import PluginTargetOrganization
from .plugin_target_organization_member import PluginTargetOrganizationMember

__all__ = ["PluginShareTarget"]

PluginShareTarget: TypeAlias = Annotated[
    Union[PluginTargetOrganization, PluginTargetRBACGroup, PluginTargetOrganizationMember], UnionDiscriminator("type")
]
