from __future__ import annotations

from typing import List, Iterable, Optional
from typing_extensions import TypedDict

from ......_types import SequenceNotStr
from .beta_claude_tag_bundle_domain_method import BetaClaudeTagBundleDomainMethod

__all__ = ["BetaClaudeTagBundleDomainMatchUpdateParam"]


class BetaClaudeTagBundleDomainMatchUpdateParam(TypedDict, total=False):
    """The requests to cover. A field left out is unchanged."""

    hosts: SequenceNotStr[str]
    """The hosts, as the whole list.

    An entry is a hostname, or `*.` followed by a domain. `*.example.com` does not
    cover `example.com` itself. To allow every host, send `["*"]`. You cannot use
    `*` in a block or with other hosts.
    """

    methods: Optional[List[BetaClaudeTagBundleDomainMethod]]
    """The HTTP methods, as the whole list.

    Null covers every method, including `POST` and `DELETE`.
    """

    path_patterns: Optional[SequenceNotStr[str]]
    """RE2 regular expressions for the paths, as the whole list.

    A pattern can match anywhere in the path. Null covers every path.
    """

    ports: Optional[Iterable[int]]
    """The port numbers, as the whole list.

    Null covers every port. It cannot be null for an allow.
    """
