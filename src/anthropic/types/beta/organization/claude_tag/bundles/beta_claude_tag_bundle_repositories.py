from typing import List
from typing_extensions import Literal

from ......_models import BaseModel

__all__ = ["BetaClaudeTagBundleRepositories"]


class BetaClaudeTagBundleRepositories(BaseModel):
    """The GitHub repositories a Bundle grants Claude read and write access to."""

    bundle_id: str
    """The Bundle's identifier, starting with `capp_`."""

    repositories: List[str]
    """
    Entries of the form `owner/repo`, or `owner/*` for every repository Claude's
    GitHub App reaches in that GitHub organization, with `host/` in front on a
    GitHub Enterprise host. Each is spelled as GitHub spells it now, and the list is
    sorted by code point after lowercasing.
    """

    type: Literal["bundle_repositories"]
