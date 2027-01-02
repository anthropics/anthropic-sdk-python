from typing import Union
from typing_extensions import Annotated, TypeAlias

from ...._models import UnionDiscriminator
from .beta_plugin_api_actor import BetaPluginAPIActor
from .beta_plugin_user_actor import BetaPluginUserActor

__all__ = ["BetaPluginActor"]

BetaPluginActor: TypeAlias = Annotated[Union[BetaPluginUserActor, BetaPluginAPIActor], UnionDiscriminator("type")]
