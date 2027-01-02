from typing_extensions import Literal, TypeAlias

__all__ = ["BetaManagedAgentsMemoryToolName"]

BetaManagedAgentsMemoryToolName: TypeAlias = Literal[
    "memory_list",
    "memory_read",
    "memory_search",
    "memory_write",
    "memory_str_replace",
    "memory_append",
    "memory_delete",
]
"""Memory tool identifier.

`memory_list`, `memory_read` and `memory_search` read. `memory_write`, `memory_str_replace`, `memory_append` and `memory_delete` write.
"""
