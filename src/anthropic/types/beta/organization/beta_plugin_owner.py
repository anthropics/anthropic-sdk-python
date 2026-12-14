from typing import Union
from typing_extensions import Annotated, TypeAlias

from ...._models import UnionDiscriminator
from .beta_plugin_owner_user import BetaPluginOwnerUser
from .beta_plugin_owner_organization import BetaPluginOwnerOrganization

__all__ = ["BetaPluginOwner"]

BetaPluginOwner: TypeAlias = Annotated[
    Union[BetaPluginOwnerOrganization, BetaPluginOwnerUser], UnionDiscriminator("type")
]
