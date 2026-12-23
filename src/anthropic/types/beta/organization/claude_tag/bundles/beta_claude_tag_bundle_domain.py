from datetime import datetime
from typing_extensions import Literal

from ......_models import BaseModel
from .beta_claude_tag_bundle_domain_match import BetaClaudeTagBundleDomainMatch
from .beta_claude_tag_bundle_domain_action import BetaClaudeTagBundleDomainAction

__all__ = ["BetaClaudeTagBundleDomain"]


class BetaClaudeTagBundleDomain(BaseModel):
    """A network rule of a Bundle.

    It allows or blocks requests in the sessions that can use the Bundle.
    """

    id: str
    """The Bundle Domain's identifier. Starts with `apr_`."""

    action: BetaClaudeTagBundleDomainAction
    """What happens to those requests."""

    bundle_id: str
    """The Bundle's identifier. Starts with `capp_`."""

    created_at: datetime
    """Time the Bundle Domain was created."""

    match: BetaClaudeTagBundleDomainMatch
    """The requests it covers."""

    read_only: bool
    """True when this API cannot update or delete the Bundle Domain."""

    type: Literal["bundle_domain"]

    updated_at: datetime
    """Time of the last change to the Bundle Domain."""
