from typing import List
from typing_extensions import Literal

from ......_models import BaseModel

__all__ = ["BetaClaudeTagBundlePlugins"]


class BetaClaudeTagBundlePlugins(BaseModel):
    """The Plugins a Bundle holds, which load in the sessions that can use the Bundle."""

    bundle_id: str
    """The Bundle's identifier. Starts with `capp_`."""

    plugin_ids: List[str]
    """The Plugins' identifiers, in the order the Bundle holds them.

    Each starts with `plugin_`, except that an entry added in claude.ai can have
    another form. Empty when it holds none.
    """

    type: Literal["bundle_plugins"]
