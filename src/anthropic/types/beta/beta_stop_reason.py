from typing_extensions import Literal, TypeAlias

__all__ = ["BetaStopReason"]

BetaStopReason: TypeAlias = Literal[
    "end_turn",
    "max_tokens",
    "stop_sequence",
    "tool_use",
    "pause_turn",
    "server_timeout",
    "compaction",
    "refusal",
    "model_context_window_exceeded",
    "schema_enforcement_failed",
]
