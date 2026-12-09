from typing import Optional

from ...._models import BaseModel

__all__ = ["BetaAnalyticsChatCoworkUnifiedChatMetrics"]


class BetaAnalyticsChatCoworkUnifiedChatMetrics(BaseModel):
    """
    Chat activity recorded while members had Chat and Cowork unified turned
    on.
    """

    connectors_used_count: int
    """
    Same measure as `chat_metrics.connectors_used_count`, for activity recorded
    while members had Chat and Cowork unified turned on.
    """

    distinct_artifacts_created_count: int
    """
    Same measure as `chat_metrics.distinct_artifacts_created_count`, for activity
    recorded while members had Chat and Cowork unified turned on. Exact in
    date-range mode: a creation belongs to exactly one day, so the per-day counts
    never overlap and their sum over the window is the exact count of distinct
    creations in it.
    """

    distinct_connectors_used_count: Optional[int] = None
    """
    Same measure as `chat_metrics.distinct_connectors_used_count`, for activity
    recorded while members had Chat and Cowork unified turned on. Approximate (HLL,
    typical error <2%) in date-range mode. Null on aggregated rows where a distinct
    count cannot be computed.
    """

    distinct_conversation_count: Optional[int] = None
    """
    Number of distinct chat conversations the user participated in while they had
    Chat and Cowork unified turned on. A chat can be left out on a day when all its
    messages count in `sessions.message_count`. Approximate (HLL, typical error <2%)
    in date-range mode. Null on aggregated rows where a distinct count cannot be
    computed.
    """

    distinct_files_uploaded_count: Optional[int] = None
    """
    Number of distinct files linked to the user while they had Chat and Cowork
    unified turned on, such as files they upload and images Claude's tools return
    while it works. Unlike `chat_metrics.distinct_files_uploaded_count`, it often
    includes files Claude delivers to them in Chat. Long text pasted into Chat
    usually counts as one file. Approximate (HLL, typical error <2%) in date-range
    mode. Null on aggregated rows where a distinct count cannot be computed.
    """

    distinct_projects_created_count: int
    """
    Same measure as `chat_metrics.distinct_projects_created_count`, for activity
    recorded while members had Chat and Cowork unified turned on. Exact in
    date-range mode: a creation belongs to exactly one day, so the per-day counts
    never overlap and their sum over the window is the exact count of distinct
    creations in it.
    """

    distinct_projects_used_count: Optional[int] = None
    """
    Same measure as `chat_metrics.distinct_projects_used_count`, for activity
    recorded while members had Chat and Cowork unified turned on. Approximate (HLL,
    typical error <2%) in date-range mode. Null on aggregated rows where a distinct
    count cannot be computed.
    """

    distinct_shared_artifacts_viewed_count: Optional[int] = None
    """Always null: shared-artifact views are not currently measured."""

    distinct_skills_used_count: Optional[int] = None
    """
    Same measure as `chat_metrics.distinct_skills_used_count`, for activity recorded
    while members had Chat and Cowork unified turned on. Approximate (HLL, typical
    error <2%) in date-range mode. Null on aggregated rows where a distinct count
    cannot be computed.
    """

    message_count: int
    """Number of chat messages sent while members had Chat and Cowork unified turned
    on.

    A chat can start counting as a Cowork session, for example when Claude runs code
    or edits a file in it. Later messages in that chat can then count in
    `sessions.message_count` instead of here. So don't compare this count directly
    with `chat_metrics.message_count`.
    """

    shared_conversations_viewed_count: int
    """
    Same measure as `chat_metrics.shared_conversations_viewed_count`, for activity
    recorded while members had Chat and Cowork unified turned on.
    """

    thinking_message_count: int
    """
    Number of chat messages that used extended thinking while members had Chat and
    Cowork unified turned on. It leaves out messages that count in
    `sessions.message_count`, and `sessions` has no thinking count.
    """
