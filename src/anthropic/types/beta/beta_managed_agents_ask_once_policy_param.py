from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaManagedAgentsAskOncePolicyParam"]


class BetaManagedAgentsAskOncePolicyParam(TypedDict, total=False):
    """The agent asks for confirmation once for each version of a skill in a session."""

    type: Required[Literal["ask_once"]]
