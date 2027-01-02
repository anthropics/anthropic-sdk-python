from typing_extensions import Literal, TypeAlias

__all__ = ["BetaComplianceReviewPolicyCategory"]

BetaComplianceReviewPolicyCategory: TypeAlias = Literal[
    "cyber",
    "bio",
    "chem",
    "radnuc",
    "cgw",
    "mgw",
    "io",
    "fraud",
    "violent_extremism",
    "surveillance",
    "human_exploitation",
    "self_harm",
    "adult_content",
    "reasoning_extraction",
    "frontier_llm",
    "compromised_key",
    "benign",
    "other",
    "undetermined",
]
"""Anthropic's label for why messages were flagged.

`radnuc` is radiological or nuclear weapons, `cgw` is conventional weapons, `mgw` is military-grade weapons systems, `io` is influence operations, and `frontier_llm` is use of the model to accelerate frontier AI research and development in restricted ways. `benign` means reviewed and found within acceptable use, and `undetermined` means that the reviewed records do not support a category judgment. New values can appear, so accept a value that you don't know.
"""
