from typing import List
from typing_extensions import Literal

from ......_models import BaseModel

__all__ = ["BetaClaudeTagBundleRepositories"]


class BetaClaudeTagBundleRepositories(BaseModel):
    """
    The GitHub repositories a Bundle grants Claude write access or read-only access to.
    """

    bundle_id: str
    """The Bundle's identifier, starting with `capp_`."""

    read_only_repositories: List[str]
    """The repositories with read-only access, spelled and sorted like `repositories`.

    A repository with write access is only in `repositories`.
    """

    repositories: List[str]
    """The repositories with write access.

    Entries of the form `owner/repo`, or `owner/*` for every repository Claude's
    GitHub App reaches in that GitHub organization, with `host/` in front on a
    GitHub Enterprise host. Each is spelled as GitHub spells it now, and the list is
    sorted by code point after lowercasing.
    """

    type: Literal["bundle_repositories"]
