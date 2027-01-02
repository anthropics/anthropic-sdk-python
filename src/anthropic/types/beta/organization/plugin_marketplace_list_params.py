from __future__ import annotations

from typing import List, Optional
from typing_extensions import TypedDict

from ...anthropic_beta_param import AnthropicBetaParam
from .beta_plugin_owner_type import BetaPluginOwnerType
from .beta_plugin_marketplace_source import BetaPluginMarketplaceSource

__all__ = ["PluginMarketplaceListParams"]


class PluginMarketplaceListParams(TypedDict, total=False):
    limit: int
    """Number of items to return per page.

    Defaults to `20`. Ranges from `1` to `1000`.
    """

    organization_id: Optional[str]
    """
    For a `read:org_audit` or `read:compliance_org_data` key created for all of a
    parent organization's linked organizations: a child organization of that parent
    to read instead of the organization the key was created in, given as the
    organization's UUID or its `org_`-prefixed ID. A value that is neither returns a
    400; an organization that is not a child of the key's parent, or where the
    Plugins API is not available, returns a 404. Any other key may pass only its own
    organization's ID here; another organization returns a 404. A key with no
    organization of its own must always pass `organization_id`.
    """

    owner_type: Optional[BetaPluginOwnerType]
    """
    `organization` for the organization's plugin marketplaces, `user` for members'
    personal plugin marketplaces.
    """

    page: Optional[str]
    """Optionally set to the `next_page` token from the previous response."""

    source: Optional[BetaPluginMarketplaceSource]
    """
    Only plugin marketplaces with this `source`: `manual` for those whose Plugins
    are uploaded; `github`, `gitlab` or `public_git` for those synchronized from a
    Git repository. `directory` (Anthropic's catalog) is never listed here.
    """

    betas: List[AnthropicBetaParam]
    """Optional header to specify the beta version(s) you want to use."""
