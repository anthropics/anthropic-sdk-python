from typing import List, Optional

from ......_models import BaseModel
from .beta_claude_tag_bundle_domain_method import BetaClaudeTagBundleDomainMethod

__all__ = ["BetaClaudeTagBundleDomainMatch"]


class BetaClaudeTagBundleDomainMatch(BaseModel):
    """The requests that a Bundle Domain covers: those that fit every field."""

    condition: Optional[str] = None
    """A CEL expression that the requests also fit.

    Null when there is none. This API cannot set it.
    """

    hosts: List[str]
    """The hosts.

    An entry is a hostname, or `*.` followed by a domain, which covers the hosts
    under that domain and not the domain itself. `["*"]` covers every host. Never
    empty.
    """

    methods: Optional[List[BetaClaudeTagBundleDomainMethod]] = None
    """The HTTP methods. Null for every method."""

    path_patterns: Optional[List[str]] = None
    """RE2 regular expressions for the paths. Null for every path."""

    ports: Optional[List[int]] = None
    """The ports. Null for every port."""
