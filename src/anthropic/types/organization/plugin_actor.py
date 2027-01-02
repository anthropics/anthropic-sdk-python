from typing import Union
from typing_extensions import Annotated, TypeAlias

from ..._models import UnionDiscriminator
from .plugin_api_actor import PluginAPIActor
from .plugin_user_actor import PluginUserActor

__all__ = ["PluginActor"]

PluginActor: TypeAlias = Annotated[Union[PluginUserActor, PluginAPIActor], UnionDiscriminator("type")]
