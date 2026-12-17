from typing import Union
from typing_extensions import Annotated, TypeAlias

from ..._models import UnionDiscriminator
from .plugin_target_rbac_group import PluginTargetRBACGroup
from .plugin_target_organization import PluginTargetOrganization

__all__ = ["PluginInstallationTarget"]

PluginInstallationTarget: TypeAlias = Annotated[
    Union[PluginTargetOrganization, PluginTargetRBACGroup], UnionDiscriminator("type")
]
