from __future__ import annotations

from typing_extensions import Required, TypedDict

__all__ = ["PluginUpdateParams"]


class PluginUpdateParams(TypedDict, total=False):
    served_version_id: Required[str]
    """
    Serve this version of the Plugin (prefixed `pluginver_`) and pin the served
    version to it; `latest` is not accepted.
    """
