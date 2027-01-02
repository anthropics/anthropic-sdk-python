from typing import List, Optional
from datetime import datetime
from typing_extensions import Literal

from ......_models import BaseModel
from .beta_claude_tag_bundle_credential_auth import BetaClaudeTagBundleCredentialAuth

__all__ = ["BetaClaudeTagBundleCredential"]


class BetaClaudeTagBundleCredential(BaseModel):
    """A secret a Bundle holds for an outside service.

    Claude Tag adds it to the requests that a session sends to that service, and does not give it to the session.
    """

    id: str
    """The credential's identifier. Starts with `apc_`."""

    allowed_hosts: List[str]
    """The hosts the credential is sent to.

    An entry is a hostname, or `*.` followed by a domain, which covers the hosts
    under that domain and not the domain itself. Never empty.
    """

    auth: BetaClaudeTagBundleCredentialAuth
    """How the credential authenticates."""

    bundle_id: str
    """The Bundle's identifier. Starts with `capp_`."""

    created_at: datetime
    """Time the credential was created."""

    display_name: str
    """The credential's name. Always set."""

    last_used_at: Optional[datetime] = None
    """Time the credential was last sent.

    Null when it never was. It can trail the last use.
    """

    path_prefixes: Optional[List[str]] = None
    """The starts of the paths the credential is sent to.

    Empty when every path is allowed. Null when `read_only` is true.
    """

    read_only: bool
    """True when this API cannot update or delete the credential.

    A person changes it in claude.ai.
    """

    type: Literal["bundle_credential"]

    updated_at: datetime
    """Time of the last change to the credential."""
