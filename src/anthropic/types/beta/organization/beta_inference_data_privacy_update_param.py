from __future__ import annotations

from typing_extensions import TypedDict

from .beta_storage_member_param import BetaStorageMemberParam
from .beta_anthropic_human_review_param import BetaAnthropicHumanReviewParam

__all__ = ["BetaInferenceDataPrivacyUpdateParam"]


class BetaInferenceDataPrivacyUpdateParam(TypedDict, total=False):
    """
    Changes to where the Workspace's retained inference data and transcript
    copies go, and to whether Anthropic's human review applies. An omitted member
    is unchanged; a member cannot be null.
    """

    human_review: BetaAnthropicHumanReviewParam
    """Whether Anthropic's human review applies to the Workspace from now on.

    `disabled` needs Anthropic's approval. When omitted, unchanged. Cannot be null.
    """

    safeguards_storage: BetaStorageMemberParam
    """
    Where the data Anthropic's safeguards systems retain for the Workspace goes once
    the change takes effect. `external` sends it to the External Storage that
    `external_storage_id` names. `internal` means no External Storage: it goes to
    Anthropic's storage or, on a cloud provider's platform, to that provider's
    storage. Organizations with zero data retention must use the Console to change
    to `internal`. For these organizations, `none` turns retention off and detaches
    this field's External Storage, while changing to `external` turns retention on.
    If an existing Workspace can't change to `external`, create a new one with that
    storage. When omitted, unchanged. Cannot be null.
    """

    transcripts_storage: BetaStorageMemberParam
    """
    Where copies of the Workspace's transcripts and its cases (Anthropic's safety
    findings about those transcripts) go once the change takes effect. `external`
    sends them to the External Storage that `external_storage_id` names. `internal`
    means no External Storage, so no more copies are made. When omitted, unchanged.
    Cannot be null.
    """
