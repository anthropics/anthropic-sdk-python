from typing_extensions import Literal, TypeAlias

__all__ = ["BetaComplianceReviewViolatedPolicyCategory"]

BetaComplianceReviewViolatedPolicyCategory: TypeAlias = Literal[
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
    "other",
]
"""A policy category that you can report as violated.

`radnuc` is radiological or nuclear weapons, `cgw` is conventional weapons, `mgw` is military-grade weapons systems, `io` is influence operations, and `frontier_llm` is use of the model to accelerate frontier AI research and development in restricted ways.
"""
