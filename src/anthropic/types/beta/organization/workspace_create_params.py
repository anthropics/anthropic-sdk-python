from __future__ import annotations

from typing import Dict, List, Optional
from typing_extensions import Required, TypedDict

from ...anthropic_beta_param import AnthropicBetaParam
from .beta_data_residency_create_config_param import BetaDataResidencyCreateConfigParam
from .beta_inference_data_privacy_create_param import BetaInferenceDataPrivacyCreateParam

__all__ = ["WorkspaceCreateParams"]


class WorkspaceCreateParams(TypedDict, total=False):
    name: Required[str]
    """Name of the Workspace."""

    data_residency: Optional[BetaDataResidencyCreateConfigParam]
    """Data residency configuration for the workspace.

    If omitted, defaults to `workspace_geo: "us"`,
    `allowed_inference_geos: "unrestricted"`, and `default_inference_geo: "global"`.
    """

    display_color: Optional[str]
    """Hex color code representing the Workspace in the Anthropic Console."""

    external_key_id: Optional[str]
    """
    ID of the customer-managed encryption key (CMEK) configuration to use for this
    Workspace. Setting this field requires CMEK to be enabled for your organization.
    When set, data stored for this Workspace is encrypted with the referenced key.
    Create key configurations with the External Keys API. On Claude Platform on AWS
    the value for an AWS KMS key is the key's ARN, and your organization's own key
    must be a single-Region key in the same Region as the Workspace. If that key is
    outside the Workspace's AWS account, it can be attached only by updating an
    active Workspace. On that platform the key is validated against this Workspace
    when it is attached, so a key-policy problem is reported as an error on this
    request. This field is write-once: once a key is attached to a Workspace it
    cannot be detached or replaced. To rotate key material, rotate the underlying
    key on your cloud KMS; the `external_key_id` stays the same.
    """

    inference_data_privacy: Optional[BetaInferenceDataPrivacyCreateParam]
    """
    Where the Workspace's retained inference data and transcript copies go, and
    whether Anthropic's human review applies. Requires `efs-2026-10-01` in the
    `anthropic-beta` header. The field can't be null. If you omit it, `human_review`
    defaults to `enabled`, and both `safeguards_storage` and `transcripts_storage`
    default to `internal`. With zero data retention, `safeguards_storage` defaults
    to `none` instead. To set this field, use an OAuth token or an API key that
    belongs to a user or a service account. An Admin API key can only set
    `safeguards_storage` to `none`, and only if the organization is on zero data
    retention and the change doesn't detach storage.
    """

    tags: Optional[Dict[str, str]]
    """User-defined tags as string key-value pairs.

    Keys may not begin with `anthropic`.
    """

    user_profile_id: Optional[str]
    """ID of a user profile to attach to the Workspace.

    Every inference request through the Workspace must then name this user profile;
    the API rejects a request that names none or a different one. The user profile
    can't be replaced or removed later, and it can't be deleted until every
    Workspace that has it is archived.
    """

    betas: List[AnthropicBetaParam]
    """Optional header to specify the beta version(s) you want to use."""
