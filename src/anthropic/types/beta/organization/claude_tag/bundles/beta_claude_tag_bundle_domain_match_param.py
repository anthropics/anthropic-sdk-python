from __future__ import annotations

from typing import List, Iterable, Optional
from typing_extensions import Required, TypedDict

from ......_types import SequenceNotStr
from .beta_claude_tag_bundle_domain_method import BetaClaudeTagBundleDomainMethod

__all__ = ["BetaClaudeTagBundleDomainMatchParam"]


class BetaClaudeTagBundleDomainMatchParam(TypedDict, total=False):
    """The requests to cover."""

    hosts: Required[SequenceNotStr[str]]
    """The hosts.

    An entry is a hostname, or `*.` followed by a domain. `*.example.com` does not
    cover `example.com` itself. To allow every host, send `["*"]`. You cannot use
    `*` in a block or with other hosts.
    """

    methods: Optional[List[BetaClaudeTagBundleDomainMethod]]
    """The HTTP methods.

    Null covers every method, including `POST` and `DELETE`. Defaults to `GET`,
    `HEAD`, and `OPTIONS` for an allow and to every method for a block.
    """

    path_patterns: Optional[SequenceNotStr[str]]
    """RE2 regular expressions for the paths.

    A pattern can match anywhere in the path. Null, the default, covers every path.
    """

    ports: Optional[Iterable[int]]
    """The port numbers.

    Defaults to `[443]` for an allow, and to null, which covers every port, for a
    block. It cannot be null for an allow.
    """
