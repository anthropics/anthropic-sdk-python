from typing import Union
from typing_extensions import Annotated, TypeAlias

from ..._models import UnionDiscriminator
from .plugin_owner_user import PluginOwnerUser
from .plugin_owner_organization import PluginOwnerOrganization

__all__ = ["PluginOwner"]

PluginOwner: TypeAlias = Annotated[Union[PluginOwnerOrganization, PluginOwnerUser], UnionDiscriminator("type")]
