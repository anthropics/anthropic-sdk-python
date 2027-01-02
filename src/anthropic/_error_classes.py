from __future__ import annotations

import json

import httpx2

from ._utils import is_mapping, extract_property
from ._exceptions import (
    ConflictError,
    NotFoundError,
    APIStatusError,
    RateLimitError,
    BadRequestError,
    OverloadedError,
    AuthenticationError,
    GatewayTimeoutError,
    InternalServerError,
    RequestTimeoutError,
    ContentTooLargeError,
    PaymentRequiredError,
    PermissionDeniedError,
    HTTPNotImplementedError,
    PreconditionFailedError,
    ServiceUnavailableError,
    ClientClosedRequestError,
    UnprocessableEntityError,
    RequestHeaderFieldsTooLargeError,
    extract_error_code,
)
from .types.file_expired_error import FileExpiredError
from .types.thread_not_found_error import ThreadNotFoundError
from .types.tool_name_conflict_error import ToolNameConflictError
from .types.beta_storage_in_use_error import BetaStorageInUseError
from .types.rbac_role_not_found_error import RBACRoleNotFoundError
from .types.file_not_downloadable_error import FileNotDownloadableError
from .types.media_download_failed_error import MediaDownloadFailedError
from .types.user_profile_required_error import UserProfileRequiredError
from .types.change_outcome_unknown_error import ChangeOutcomeUnknownError
from .types.compaction_unavailable_error import CompactionUnavailableError
from .types.storage_quota_exceeded_error import StorageQuotaExceededError
from .types.user_profile_not_found_error import UserProfileNotFoundError
from .types.beta_cmek_not_ruled_out_error import BetaCMEKNotRuledOutError
from .types.media_processing_failed_error import MediaProcessingFailedError
from .types.shared.skill_name_taken_error import SkillNameTakenError
from .types.organization.scan_failed_error import ScanFailedError
from .types.shared.cmek_key_disabled_error import CMEKKeyDisabledError
from .types.shared.cmek_not_approved_error import CMEKNotApprovedError
from .types.shared.storage_not_ready_error import StorageNotReadyError
from .types.thread_already_continued_error import ThreadAlreadyContinuedError
from .types.beta_credential_read_only_error import BetaCredentialReadOnlyError
from .types.beta_region_not_supported_error import BetaRegionNotSupportedError
from .types.beta_request_body_timeout_error import BetaRequestBodyTimeoutError
from .types.beta_storage_not_approved_error import BetaStorageNotApprovedError
from .types.org_member_limit_exceeded_error import OrgMemberLimitExceededError
from .types.organization.scan_pending_error import ScanPendingError
from .types.thread_continue_in_flight_error import ThreadContinueInFlightError
from .types.tool_reference_unresolved_error import ToolReferenceUnresolvedError
from .types.user_profile_not_billable_error import UserProfileNotBillableError
from .types.beta.beta_invalid_metadata_error import BetaInvalidMetadataError
from .types.compaction_block_ambiguous_error import CompactionBlockAmbiguousError
from .types.compaction_block_misplaced_error import CompactionBlockMisplacedError
from .types.compaction_incomplete_turn_error import CompactionIncompleteTurnError
from .types.image_dimensions_too_large_error import ImageDimensionsTooLargeError
from .types.shared.ramp_limit_exceeded_error import RampLimitExceededError
from .types.shared.unsupported_charset_error import UnsupportedCharsetError
from .types.thread_unsupported_request_error import ThreadUnsupportedRequestError
from .types.beta.beta_approval_required_error import BetaApprovalRequiredError
from .types.beta.beta_invalid_tag_value_error import BetaInvalidTagValueError
from .types.beta_credential_host_in_use_error import BetaCredentialHostInUseError
from .types.beta_external_key_not_found_error import BetaExternalKeyNotFoundError
from .types.compaction_content_mismatch_error import CompactionContentMismatchError
from .types.organization.already_member_error import AlreadyMemberError
from .types.shared.cmek_key_unreachable_error import CMEKKeyUnreachableError
from .types.shared.organization_on_hold_error import OrganizationOnHoldError
from .types.thread_fingerprint_mismatch_error import ThreadFingerprintMismatchError
from .types.beta_ip_not_in_allowed_range_error import BetaIPNotInAllowedRangeError
from .types.beta_mcp_server_name_invalid_error import BetaMCPServerNameInvalidError
from .types.compaction_signature_invalid_error import CompactionSignatureInvalidError
from .types.concurrent_membership_change_error import ConcurrentMembershipChangeError
from .types.document_text_limit_exceeded_error import DocumentTextLimitExceededError
from .types.api_key_requester_unconfirmed_error import APIKeyRequesterUnconfirmedError
from .types.beta_credential_auth_required_error import BetaCredentialAuthRequiredError
from .types.beta_gcp_project_not_verified_error import BetaGCPProjectNotVerifiedError
from .types.shared.inference_geo_required_error import InferenceGeoRequiredError
from .types.available_tools_limit_exceeded_error import AvailableToolsLimitExceededError
from .types.beta.beta_environment_archived_error import BetaEnvironmentArchivedError
from .types.beta_credential_already_exists_error import BetaCredentialAlreadyExistsError
from .types.beta_credential_limit_exceeded_error import BetaCredentialLimitExceededError
from .types.organization.plugin_name_taken_error import PluginNameTakenError
from .types.shared.linked_billing_required_error import LinkedBillingRequiredError
from .types.beta.beta_environment_not_found_error import BetaEnvironmentNotFoundError
from .types.beta.beta_report_page_too_large_error import BetaReportPageTooLargeError
from .types.beta_cmek_operation_unsupported_error import BetaCMEKOperationUnsupportedError
from .types.beta_credential_host_restricted_error import BetaCredentialHostRestrictedError
from .types.compaction_nothing_to_summarize_error import CompactionNothingToSummarizeError
from .types.shared.cmek_context_unavailable_error import CMEKContextUnavailableError
from .types.shared.cmek_key_network_blocked_error import CMEKKeyNetworkBlockedError
from .types.beta.beta_too_many_report_groups_error import BetaTooManyReportGroupsError
from .types.beta_credential_host_not_allowed_error import BetaCredentialHostNotAllowedError
from .types.beta_remote_sessions_not_enabled_error import BetaRemoteSessionsNotEnabledError
from .types.compaction_tool_changes_mismatch_error import CompactionToolChangesMismatchError
from .types.shared.sandbox_egress_restricted_error import SandboxEgressRestrictedError
from .types.skill_read_blocked_undecryptable_error import SkillReadBlockedUndecryptableError
from .types.organization.external_key_changed_error import ExternalKeyChangedError
from .types.organization.key_profile_mismatch_error import KeyProfileMismatchError
from .types.organization.registration_pending_error import RegistrationPendingError
from .types.organization.user_profile_cleared_error import UserProfileClearedError
from .types.beta.beta_resumption_token_invalid_error import BetaResumptionTokenInvalidError
from .types.organization.compliance_api_in_use_error import ComplianceAPIInUseError
from .types.organization.invite_already_exists_error import InviteAlreadyExistsError
from .types.shared.claude_code_version_too_old_error import ClaudeCodeVersionTooOldError
from .types.beta.beta_organization_not_eligible_error import BetaOrganizationNotEligibleError
from .types.beta.beta_resumption_token_required_error import BetaResumptionTokenRequiredError
from .types.beta.beta_resumption_token_unusable_error import BetaResumptionTokenUnusableError
from .types.beta_external_key_provider_mismatch_error import BetaExternalKeyProviderMismatchError
from .types.compaction_too_many_tool_references_error import CompactionTooManyToolReferencesError
from .types.shared.contract_spend_limit_reached_error import ContractSpendLimitReachedError
from .types.shared.enforced_spend_limit_reached_error import EnforcedSpendLimitReachedError
from .types.shared.parent_organization_required_error import ParentOrganizationRequiredError
from .types.user_profile_billing_not_authorized_error import UserProfileBillingNotAuthorizedError
from .types.beta.beta_human_review_not_available_error import BetaHumanReviewNotAvailableError
from .types.beta.beta_invalid_config_type_change_error import BetaInvalidConfigTypeChangeError
from .types.beta.beta_legal_attestation_required_error import BetaLegalAttestationRequiredError
from .types.beta.beta_resumption_request_changed_error import BetaResumptionRequestChangedError
from .types.shared.request_body_encoding_invalid_error import RequestBodyEncodingInvalidError
from .types.beta.beta_environment_create_disabled_error import BetaEnvironmentCreateDisabledError
from .types.beta.beta_environment_update_disabled_error import BetaEnvironmentUpdateDisabledError
from .types.beta.organization.beta_bundle_on_call_error import BetaBundleOnCallError
from .types.beta.organization.beta_grant_required_error import BetaGrantRequiredError
from .types.organization.email_domain_not_allowed_error import EmailDomainNotAllowedError
from .types.organization.storage_profile_mismatch_error import StorageProfileMismatchError
from .types.beta_organization_mcp_servers_disabled_error import BetaOrganizationMCPServersDisabledError
from .types.beta_organization_not_enrolled_in_beta_error import BetaOrganizationNotEnrolledInBetaError
from .types.organization.baa_confirmation_required_error import BAAConfirmationRequiredError
from .types.organization.cannot_remove_last_member_error import CannotRemoveLastMemberError
from .types.schema_compilation_rate_limit_exceeded_error import SchemaCompilationRateLimitExceededError
from .types.shared.organization_type_not_supported_error import OrganizationTypeNotSupportedError
from .types.shared.organization_url_fetch_disabled_error import OrganizationURLFetchDisabledError
from .types.shared.workspace_human_review_disabled_error import WorkspaceHumanReviewDisabledError
from .types.beta.organization.beta_domain_read_only_error import BetaDomainReadOnlyError
from .types.organization.org_api_key_limit_exceeded_error import OrgAPIKeyLimitExceededError
from .types.organization.workspace_policy_violation_error import WorkspacePolicyViolationError
from .types.shared.organization_media_urls_disabled_error import OrganizationMediaURLsDisabledError
from .types.beta.organization.beta_block_not_removed_error import BetaBlockNotRemovedError
from .types.beta.organization.beta_ip_allowlist_busy_error import BetaIPAllowlistBusyError
from .types.shared.request_body_encoding_unsupported_error import RequestBodyEncodingUnsupportedError
from .types.beta.beta_authorization_check_unavailable_error import BetaAuthorizationCheckUnavailableError
from .types.beta.organization.beta_block_not_recorded_error import BetaBlockNotRecordedError
from .types.beta.organization.beta_repository_renamed_error import BetaRepositoryRenamedError
from .types.beta.organization.beta_unsupported_region_error import BetaUnsupportedRegionError
from .types.organization.workspace_created_incomplete_error import WorkspaceCreatedIncompleteError
from .types.shared.claude_code_key_creator_not_member_error import ClaudeCodeKeyCreatorNotMemberError
from .types.shared.request_json_values_limit_exceeded_error import RequestJSONValuesLimitExceededError
from .types.beta.organization.beta_invalid_storage_arn_error import BetaInvalidStorageARNError
from .types.beta.organization.beta_repository_writable_error import BetaRepositoryWritableError
from .types.beta.organization.beta_too_many_connectors_error import BetaTooManyConnectorsError
from .types.beta.organization.apps.beta_unknown_tag_key_error import BetaUnknownTagKeyError
from .types.beta.organization.beta_cannot_sign_out_self_error import BetaCannotSignOutSelfError
from .types.beta.organization.beta_plugin_not_available_error import BetaPluginNotAvailableError
from .types.beta.organization.beta_provider_not_allowed_error import BetaProviderNotAllowedError
from .types.beta.organization.beta_rbac_group_not_found_error import BetaRBACGroupNotFoundError
from .types.beta.organization.beta_repository_read_only_error import BetaRepositoryReadOnlyError
from .types.organization.external_key_validation_failed_error import ExternalKeyValidationFailedError
from .types.organization.rbac_group_grants_owner_access_error import RBACGroupGrantsOwnerAccessError
from .types.beta.beta_resumption_token_check_unavailable_error import BetaResumptionTokenCheckUnavailableError
from .types.beta.organization.apps.beta_tag_key_archived_error import BetaTagKeyArchivedError
from .types.beta.organization.apps.beta_tag_key_not_list_error import BetaTagKeyNotListError
from .types.beta.organization.beta_api_key_scope_missing_error import BetaAPIKeyScopeMissingError
from .types.beta.organization.beta_bundle_limit_exceeded_error import BetaBundleLimitExceededError
from .types.beta.organization.beta_cannot_sign_out_owner_error import BetaCannotSignOutOwnerError
from .types.beta.organization.beta_connector_unavailable_error import BetaConnectorUnavailableError
from .types.beta.organization.beta_domain_already_exists_error import BetaDomainAlreadyExistsError
from .types.beta.organization.beta_domain_limit_exceeded_error import BetaDomainLimitExceededError
from .types.beta.organization.beta_plugin_limit_exceeded_error import BetaPluginLimitExceededError
from .types.organization.storage_attached_during_archive_error import StorageAttachedDuringArchiveError
from .types.organization.workspace_member_limit_exceeded_error import WorkspaceMemberLimitExceededError
from .types.shared.request_body_too_large_after_decoding_error import RequestBodyTooLargeAfterDecodingError
from .types.beta.organization.beta_storage_not_attachable_error import BetaStorageNotAttachableError
from .types.organization.external_key_in_workspace_policy_error import ExternalKeyInWorkspacePolicyError
from .types.organization.workspace_api_key_limit_exceeded_error import WorkspaceAPIKeyLimitExceededError
from .types.beta.organization.apps.beta_tag_value_archived_error import BetaTagValueArchivedError
from .types.beta.organization.beta_external_storage_in_use_error import BetaExternalStorageInUseError
from .types.organization.external_key_validation_timed_out_error import ExternalKeyValidationTimedOutError
from .types.shared.linked_organization_billing_unavailable_error import LinkedOrganizationBillingUnavailableError
from .types.shared.linked_organization_spend_limit_reached_error import LinkedOrganizationSpendLimitReachedError
from .types.beta.organization.beta_connector_request_denied_error import BetaConnectorRequestDeniedError
from .types.beta.organization.beta_connector_requires_setup_error import BetaConnectorRequiresSetupError
from .types.beta.organization.beta_repository_not_available_error import BetaRepositoryNotAvailableError
from .types.beta.organization.beta_storage_capacity_reached_error import BetaStorageCapacityReachedError
from .types.beta.organization.beta_repository_limit_exceeded_error import BetaRepositoryLimitExceededError
from .types.organization.rbac_group_owner_access_unconfirmed_error import RBACGroupOwnerAccessUnconfirmedError
from .types.beta.organization.apps.beta_tag_value_not_on_list_error import BetaTagValueNotOnListError
from .types.beta.organization.beta_connector_request_approved_error import BetaConnectorRequestApprovedError
from .types.beta.organization.beta_storage_already_registered_error import BetaStorageAlreadyRegisteredError
from .types.beta.organization.beta_ip_allowlist_would_lock_out_error import BetaIPAllowlistWouldLockOutError
from .types.beta.organization.beta_storage_verification_failed_error import BetaStorageVerificationFailedError
from .types.beta.organization.beta_too_many_connector_requests_error import BetaTooManyConnectorRequestsError
from .types.beta.user_profiles.beta_eligibility_list_not_found_error import BetaEligibilityListNotFoundError
from .types.beta.organization.beta_connector_previously_removed_error import BetaConnectorPreviouslyRemovedError
from .types.beta.organization.beta_ip_allowlist_duplicate_range_error import BetaIPAllowlistDuplicateRangeError
from .types.beta.organization.beta_ip_allowlist_range_too_broad_error import BetaIPAllowlistRangeTooBroadError
from .types.beta.organization.beta_ip_allowlist_too_many_ranges_error import BetaIPAllowlistTooManyRangesError
from .types.beta.organization.beta_storage_attach_limit_reached_error import BetaStorageAttachLimitReachedError
from .types.beta.organization.beta_storage_changed_concurrently_error import BetaStorageChangedConcurrentlyError
from .types.beta.organization.beta_transcripts_storage_required_error import BetaTranscriptsStorageRequiredError
from .types.beta_gcp_project_controlled_by_another_organization_error import (
    BetaGCPProjectControlledByAnotherOrganizationError,
)
from .types.beta.environments.beta_heartbeat_precondition_failed_error import BetaHeartbeatPreconditionFailedError
from .types.beta.organization.beta_cannot_sign_out_primary_owner_error import BetaCannotSignOutPrimaryOwnerError
from .types.beta.organization.beta_claude_tag_writes_not_enabled_error import BetaClaudeTagWritesNotEnabledError
from .types.beta.organization.beta_ip_allowlist_changes_disabled_error import BetaIPAllowlistChangesDisabledError
from .types.beta.organization.beta_ip_allowlist_too_many_changes_error import BetaIPAllowlistTooManyChangesError
from .types.beta.organization.beta_ip_allowlist_version_mismatch_error import BetaIPAllowlistVersionMismatchError
from .types.beta.organization.beta_cannot_sign_out_managed_member_error import BetaCannotSignOutManagedMemberError
from .types.beta.organization.beta_external_storage_not_available_error import BetaExternalStorageNotAvailableError
from .types.beta.organization.beta_storage_profile_still_required_error import BetaStorageProfileStillRequiredError
from .types.beta.organization.beta_workspace_changed_concurrently_error import BetaWorkspaceChangedConcurrentlyError
from .types.beta.user_profiles.beta_eligibility_list_file_retired_error import BetaEligibilityListFileRetiredError
from .types.beta.organization.apps.beta_too_many_listed_tag_values_error import BetaTooManyListedTagValuesError
from .types.beta.organization.beta_bundle_attachment_not_supported_error import BetaBundleAttachmentNotSupportedError
from .types.beta.organization.beta_cannot_sign_out_membership_admin_error import BetaCannotSignOutMembershipAdminError
from .types.beta.organization.apps.beta_too_many_unlisted_tag_values_error import BetaTooManyUnlistedTagValuesError
from .types.beta.organization.beta_cannot_sign_out_privileged_member_error import BetaCannotSignOutPrivilegedMemberError
from .types.beta.organization.beta_claude_tag_credentials_not_enabled_error import (
    BetaClaudeTagCredentialsNotEnabledError,
)
from .types.organization.cannot_invite_emails_with_unverified_domains_error import (
    CannotInviteEmailsWithUnverifiedDomainsError,
)
from .types.beta.organization.beta_compliance_configuration_restricted_error import (
    BetaComplianceConfigurationRestrictedError,
)
from .types.beta.organization.beta_external_storage_in_workspace_policy_error import (
    BetaExternalStorageInWorkspacePolicyError,
)
from .types.beta.organization.claude_code.beta_cmek_feature_unsupported_error import BetaCMEKFeatureUnsupportedError
from .types.beta.organization.beta_human_review_on_with_external_storage_error import (
    BetaHumanReviewOnWithExternalStorageError,
)
from .types.beta.organization.beta_ip_allowlist_cannot_remove_last_range_error import (
    BetaIPAllowlistCannotRemoveLastRangeError,
)
from .types.beta.organization.beta_slack_channel_set_up_settings_refused_error import (
    BetaSlackChannelSetUpSettingsRefusedError,
)
from .types.beta.organization.beta_slack_channel_set_up_settings_conflict_error import (
    BetaSlackChannelSetUpSettingsConflictError,
)
from .types.beta.organization.beta_spend_limits_admin_api_writes_not_enabled_error import (
    BetaSpendLimitsAdminAPIWritesNotEnabledError,
)
from .types.beta.organization.beta_organization_level_scoped_api_key_required_error import (
    BetaOrganizationLevelScopedAPIKeyRequiredError,
)
from .types.beta.organization.beta_slack_channel_set_up_environment_not_found_error import (
    BetaSlackChannelSetUpEnvironmentNotFoundError,
)
from .types.beta.organization.claude_code.beta_rbac_group_order_limit_exceeded_error import (
    BetaRBACGroupOrderLimitExceededError,
)
from .types.beta.organization.claude_code.beta_settings_history_limit_exceeded_error import (
    BetaSettingsHistoryLimitExceededError,
)
from .types.beta.organization.claude_code.beta_settings_document_limit_exceeded_error import (
    BetaSettingsDocumentLimitExceededError,
)
from .types.beta.organization.claude_code.beta_rbac_group_managed_settings_not_found_error import (
    BetaRBACGroupManagedSettingsNotFoundError,
)

ERROR_CLASSES: dict[tuple[int, str | None], type[APIStatusError]] = {
    (400, None): BadRequestError,
    (401, None): AuthenticationError,
    (402, None): PaymentRequiredError,
    (403, None): PermissionDeniedError,
    (404, None): NotFoundError,
    (408, None): RequestTimeoutError,
    (409, None): ConflictError,
    (412, None): PreconditionFailedError,
    (413, None): ContentTooLargeError,
    (422, None): UnprocessableEntityError,
    (429, None): RateLimitError,
    (431, None): RequestHeaderFieldsTooLargeError,
    (499, None): ClientClosedRequestError,
    (501, None): HTTPNotImplementedError,
    (503, None): ServiceUnavailableError,
    (504, None): GatewayTimeoutError,
    (529, None): OverloadedError,
    (400, "already_member"): AlreadyMemberError,
    (400, "approval_required"): BetaApprovalRequiredError,
    (400, "available_tools_limit_exceeded"): AvailableToolsLimitExceededError,
    (400, "baa_confirmation_required"): BAAConfirmationRequiredError,
    (400, "bundle_attachment_not_supported"): BetaBundleAttachmentNotSupportedError,
    (400, "bundle_limit_exceeded"): BetaBundleLimitExceededError,
    (400, "bundle_on_call"): BetaBundleOnCallError,
    (400, "cannot_invite_emails_with_unverified_domains"): CannotInviteEmailsWithUnverifiedDomainsError,
    (400, "cannot_remove_last_member"): CannotRemoveLastMemberError,
    (400, "cannot_sign_out_primary_owner"): BetaCannotSignOutPrimaryOwnerError,
    (400, "cannot_sign_out_self"): BetaCannotSignOutSelfError,
    (400, "claude_code_key_creator_not_member"): ClaudeCodeKeyCreatorNotMemberError,
    (400, "claude_code_version_too_old"): ClaudeCodeVersionTooOldError,
    (400, "cmek_feature_unsupported"): BetaCMEKFeatureUnsupportedError,
    (400, "cmek_key_disabled"): CMEKKeyDisabledError,
    (400, "cmek_key_network_blocked"): CMEKKeyNetworkBlockedError,
    (400, "cmek_not_approved"): CMEKNotApprovedError,
    (400, "cmek_not_ruled_out"): BetaCMEKNotRuledOutError,
    (400, "cmek_operation_unsupported"): BetaCMEKOperationUnsupportedError,
    (400, "compaction_block_ambiguous"): CompactionBlockAmbiguousError,
    (400, "compaction_block_misplaced"): CompactionBlockMisplacedError,
    (400, "compaction_content_mismatch"): CompactionContentMismatchError,
    (400, "compaction_incomplete_turn"): CompactionIncompleteTurnError,
    (400, "compaction_nothing_to_summarize"): CompactionNothingToSummarizeError,
    (400, "compaction_signature_invalid"): CompactionSignatureInvalidError,
    (400, "compaction_too_many_tool_references"): CompactionTooManyToolReferencesError,
    (400, "compaction_tool_changes_mismatch"): CompactionToolChangesMismatchError,
    (400, "compliance_api_in_use"): ComplianceAPIInUseError,
    (400, "connector_previously_removed"): BetaConnectorPreviouslyRemovedError,
    (400, "connector_request_approved"): BetaConnectorRequestApprovedError,
    (400, "connector_request_denied"): BetaConnectorRequestDeniedError,
    (400, "connector_requires_setup"): BetaConnectorRequiresSetupError,
    (400, "connector_unavailable"): BetaConnectorUnavailableError,
    (400, "credential_auth_required"): BetaCredentialAuthRequiredError,
    (400, "credential_host_not_allowed"): BetaCredentialHostNotAllowedError,
    (400, "credential_host_restricted"): BetaCredentialHostRestrictedError,
    (400, "credential_limit_exceeded"): BetaCredentialLimitExceededError,
    (400, "credential_read_only"): BetaCredentialReadOnlyError,
    (400, "document_text_limit_exceeded"): DocumentTextLimitExceededError,
    (400, "domain_limit_exceeded"): BetaDomainLimitExceededError,
    (400, "domain_read_only"): BetaDomainReadOnlyError,
    (400, "email_domain_not_allowed"): EmailDomainNotAllowedError,
    (400, "environment_archived"): BetaEnvironmentArchivedError,
    (400, "external_key_in_workspace_policy"): ExternalKeyInWorkspacePolicyError,
    (400, "external_key_not_found"): BetaExternalKeyNotFoundError,
    (400, "external_key_provider_mismatch"): BetaExternalKeyProviderMismatchError,
    (400, "external_key_validation_failed"): ExternalKeyValidationFailedError,
    (400, "external_key_validation_timed_out"): ExternalKeyValidationTimedOutError,
    (400, "external_storage_in_use"): BetaExternalStorageInUseError,
    (400, "external_storage_in_workspace_policy"): BetaExternalStorageInWorkspacePolicyError,
    (400, "external_storage_not_available"): BetaExternalStorageNotAvailableError,
    (400, "file_not_downloadable"): FileNotDownloadableError,
    (400, "gcp_project_not_verified"): BetaGCPProjectNotVerifiedError,
    (400, "grant_required"): BetaGrantRequiredError,
    (400, "human_review_not_available"): BetaHumanReviewNotAvailableError,
    (400, "human_review_on_with_external_storage"): BetaHumanReviewOnWithExternalStorageError,
    (400, "image_dimensions_too_large"): ImageDimensionsTooLargeError,
    (400, "inference_geo_required"): InferenceGeoRequiredError,
    (400, "invalid_config_type_change"): BetaInvalidConfigTypeChangeError,
    (400, "invalid_metadata"): BetaInvalidMetadataError,
    (400, "invalid_storage_arn"): BetaInvalidStorageARNError,
    (400, "invalid_tag_value"): BetaInvalidTagValueError,
    (400, "invite_already_exists"): InviteAlreadyExistsError,
    (400, "ip_allowlist_cannot_remove_last_range"): BetaIPAllowlistCannotRemoveLastRangeError,
    (400, "ip_allowlist_duplicate_range"): BetaIPAllowlistDuplicateRangeError,
    (400, "ip_allowlist_range_too_broad"): BetaIPAllowlistRangeTooBroadError,
    (400, "ip_allowlist_too_many_changes"): BetaIPAllowlistTooManyChangesError,
    (400, "ip_allowlist_too_many_ranges"): BetaIPAllowlistTooManyRangesError,
    (400, "ip_allowlist_would_lock_out"): BetaIPAllowlistWouldLockOutError,
    (400, "key_profile_mismatch"): KeyProfileMismatchError,
    (400, "legal_attestation_required"): BetaLegalAttestationRequiredError,
    (400, "mcp_server_name_invalid"): BetaMCPServerNameInvalidError,
    (400, "media_download_failed"): MediaDownloadFailedError,
    (400, "media_processing_failed"): MediaProcessingFailedError,
    (400, "org_api_key_limit_exceeded"): OrgAPIKeyLimitExceededError,
    (400, "org_member_limit_exceeded"): OrgMemberLimitExceededError,
    (400, "organization_not_eligible"): BetaOrganizationNotEligibleError,
    (400, "organization_not_enrolled_in_beta"): BetaOrganizationNotEnrolledInBetaError,
    (400, "organization_on_hold"): OrganizationOnHoldError,
    (400, "organization_type_not_supported"): OrganizationTypeNotSupportedError,
    (400, "organization_url_fetch_disabled"): OrganizationURLFetchDisabledError,
    (400, "parent_organization_required"): ParentOrganizationRequiredError,
    (400, "plugin_limit_exceeded"): BetaPluginLimitExceededError,
    (400, "plugin_not_available"): BetaPluginNotAvailableError,
    (400, "provider_not_allowed"): BetaProviderNotAllowedError,
    (400, "rbac_group_grants_owner_access"): RBACGroupGrantsOwnerAccessError,
    (400, "rbac_group_order_limit_exceeded"): BetaRBACGroupOrderLimitExceededError,
    (400, "rbac_group_owner_access_unconfirmed"): RBACGroupOwnerAccessUnconfirmedError,
    (400, "region_not_supported"): BetaRegionNotSupportedError,
    (400, "report_page_too_large"): BetaReportPageTooLargeError,
    (400, "repository_limit_exceeded"): BetaRepositoryLimitExceededError,
    (400, "repository_not_available"): BetaRepositoryNotAvailableError,
    (400, "repository_read_only"): BetaRepositoryReadOnlyError,
    (400, "repository_renamed"): BetaRepositoryRenamedError,
    (400, "repository_writable"): BetaRepositoryWritableError,
    (400, "request_body_encoding_invalid"): RequestBodyEncodingInvalidError,
    (400, "request_body_encoding_unsupported"): RequestBodyEncodingUnsupportedError,
    (400, "request_body_timeout"): BetaRequestBodyTimeoutError,
    (400, "request_json_values_limit_exceeded"): RequestJSONValuesLimitExceededError,
    (400, "resumption_request_changed"): BetaResumptionRequestChangedError,
    (400, "resumption_token_invalid"): BetaResumptionTokenInvalidError,
    (400, "resumption_token_required"): BetaResumptionTokenRequiredError,
    (400, "resumption_token_unusable"): BetaResumptionTokenUnusableError,
    (400, "scan_failed"): ScanFailedError,
    (400, "settings_document_limit_exceeded"): BetaSettingsDocumentLimitExceededError,
    (400, "settings_history_limit_exceeded"): BetaSettingsHistoryLimitExceededError,
    (400, "slack_channel_set_up_settings_refused"): BetaSlackChannelSetUpSettingsRefusedError,
    (400, "storage_attach_limit_reached"): BetaStorageAttachLimitReachedError,
    (400, "storage_capacity_reached"): BetaStorageCapacityReachedError,
    (400, "storage_not_approved"): BetaStorageNotApprovedError,
    (400, "storage_not_attachable"): BetaStorageNotAttachableError,
    (400, "storage_profile_mismatch"): StorageProfileMismatchError,
    (400, "storage_profile_still_required"): BetaStorageProfileStillRequiredError,
    (400, "storage_quota_exceeded"): StorageQuotaExceededError,
    (400, "storage_verification_failed"): BetaStorageVerificationFailedError,
    (400, "tag_key_archived"): BetaTagKeyArchivedError,
    (400, "tag_key_not_list"): BetaTagKeyNotListError,
    (400, "tag_value_archived"): BetaTagValueArchivedError,
    (400, "tag_value_not_on_list"): BetaTagValueNotOnListError,
    (400, "thread_already_continued"): ThreadAlreadyContinuedError,
    (400, "thread_continue_in_flight"): ThreadContinueInFlightError,
    (400, "thread_fingerprint_mismatch"): ThreadFingerprintMismatchError,
    (400, "thread_unsupported_request"): ThreadUnsupportedRequestError,
    (400, "too_many_connector_requests"): BetaTooManyConnectorRequestsError,
    (400, "too_many_connectors"): BetaTooManyConnectorsError,
    (400, "too_many_listed_tag_values"): BetaTooManyListedTagValuesError,
    (400, "too_many_report_groups"): BetaTooManyReportGroupsError,
    (400, "too_many_unlisted_tag_values"): BetaTooManyUnlistedTagValuesError,
    (400, "tool_name_conflict"): ToolNameConflictError,
    (400, "tool_reference_unresolved"): ToolReferenceUnresolvedError,
    (400, "transcripts_storage_required"): BetaTranscriptsStorageRequiredError,
    (400, "unknown_tag_key"): BetaUnknownTagKeyError,
    (400, "unsupported_charset"): UnsupportedCharsetError,
    (400, "unsupported_region"): BetaUnsupportedRegionError,
    (400, "user_profile_cleared"): UserProfileClearedError,
    (400, "user_profile_not_found"): UserProfileNotFoundError,
    (400, "user_profile_required"): UserProfileRequiredError,
    (400, "workspace_api_key_limit_exceeded"): WorkspaceAPIKeyLimitExceededError,
    (400, "workspace_human_review_disabled"): WorkspaceHumanReviewDisabledError,
    (400, "workspace_member_limit_exceeded"): WorkspaceMemberLimitExceededError,
    (400, "workspace_policy_violation"): WorkspacePolicyViolationError,
    (402, "linked_organization_billing_unavailable"): LinkedOrganizationBillingUnavailableError,
    (402, "linked_organization_spend_limit_reached"): LinkedOrganizationSpendLimitReachedError,
    (403, "api_key_requester_unconfirmed"): APIKeyRequesterUnconfirmedError,
    (403, "api_key_scope_missing"): BetaAPIKeyScopeMissingError,
    (403, "cannot_sign_out_managed_member"): BetaCannotSignOutManagedMemberError,
    (403, "cannot_sign_out_membership_admin"): BetaCannotSignOutMembershipAdminError,
    (403, "cannot_sign_out_owner"): BetaCannotSignOutOwnerError,
    (403, "cannot_sign_out_privileged_member"): BetaCannotSignOutPrivilegedMemberError,
    (403, "claude_tag_credentials_not_enabled"): BetaClaudeTagCredentialsNotEnabledError,
    (403, "claude_tag_writes_not_enabled"): BetaClaudeTagWritesNotEnabledError,
    (403, "compliance_configuration_restricted"): BetaComplianceConfigurationRestrictedError,
    (403, "environment_create_disabled"): BetaEnvironmentCreateDisabledError,
    (403, "environment_update_disabled"): BetaEnvironmentUpdateDisabledError,
    (403, "ip_allowlist_changes_disabled"): BetaIPAllowlistChangesDisabledError,
    (403, "ip_not_in_allowed_range"): BetaIPNotInAllowedRangeError,
    (403, "linked_billing_required"): LinkedBillingRequiredError,
    (403, "organization_level_scoped_api_key_required"): BetaOrganizationLevelScopedAPIKeyRequiredError,
    (403, "organization_mcp_servers_disabled"): BetaOrganizationMCPServersDisabledError,
    (403, "organization_media_urls_disabled"): OrganizationMediaURLsDisabledError,
    (403, "remote_sessions_not_enabled"): BetaRemoteSessionsNotEnabledError,
    (403, "sandbox_egress_restricted"): SandboxEgressRestrictedError,
    (403, "spend_limits_admin_api_writes_not_enabled"): BetaSpendLimitsAdminAPIWritesNotEnabledError,
    (403, "user_profile_billing_not_authorized"): UserProfileBillingNotAuthorizedError,
    (403, "user_profile_not_billable"): UserProfileNotBillableError,
    (404, "eligibility_list_file_retired"): BetaEligibilityListFileRetiredError,
    (404, "eligibility_list_not_found"): BetaEligibilityListNotFoundError,
    (404, "environment_not_found"): BetaEnvironmentNotFoundError,
    (404, "file_expired"): FileExpiredError,
    (404, "rbac_group_managed_settings_not_found"): BetaRBACGroupManagedSettingsNotFoundError,
    (404, "rbac_group_not_found"): BetaRBACGroupNotFoundError,
    (404, "rbac_role_not_found"): RBACRoleNotFoundError,
    (404, "slack_channel_set_up_environment_not_found"): BetaSlackChannelSetUpEnvironmentNotFoundError,
    (404, "thread_not_found"): ThreadNotFoundError,
    (409, "concurrent_membership_change"): ConcurrentMembershipChangeError,
    (409, "credential_already_exists"): BetaCredentialAlreadyExistsError,
    (409, "credential_host_in_use"): BetaCredentialHostInUseError,
    (409, "domain_already_exists"): BetaDomainAlreadyExistsError,
    (409, "external_key_changed"): ExternalKeyChangedError,
    (409, "gcp_project_controlled_by_another_organization"): BetaGCPProjectControlledByAnotherOrganizationError,
    (409, "ip_allowlist_busy"): BetaIPAllowlistBusyError,
    (409, "ip_allowlist_version_mismatch"): BetaIPAllowlistVersionMismatchError,
    (409, "plugin_name_taken"): PluginNameTakenError,
    (409, "scan_pending"): ScanPendingError,
    (409, "skill_name_taken"): SkillNameTakenError,
    (409, "skill_read_blocked_undecryptable"): SkillReadBlockedUndecryptableError,
    (409, "slack_channel_set_up_settings_conflict"): BetaSlackChannelSetUpSettingsConflictError,
    (409, "storage_already_registered"): BetaStorageAlreadyRegisteredError,
    (409, "storage_attached_during_archive"): StorageAttachedDuringArchiveError,
    (409, "storage_changed_concurrently"): BetaStorageChangedConcurrentlyError,
    (409, "storage_in_use"): BetaStorageInUseError,
    (409, "workspace_changed_concurrently"): BetaWorkspaceChangedConcurrentlyError,
    (412, "heartbeat_precondition_failed"): BetaHeartbeatPreconditionFailedError,
    (413, "request_body_too_large_after_decoding"): RequestBodyTooLargeAfterDecodingError,
    (429, "contract_spend_limit_reached"): ContractSpendLimitReachedError,
    (429, "enforced_spend_limit_reached"): EnforcedSpendLimitReachedError,
    (429, "ramp_limit_exceeded"): RampLimitExceededError,
    (429, "schema_compilation_rate_limit_exceeded"): SchemaCompilationRateLimitExceededError,
    (503, "authorization_check_unavailable"): BetaAuthorizationCheckUnavailableError,
    (503, "block_not_recorded"): BetaBlockNotRecordedError,
    (503, "block_not_removed"): BetaBlockNotRemovedError,
    (503, "change_outcome_unknown"): ChangeOutcomeUnknownError,
    (503, "cmek_context_unavailable"): CMEKContextUnavailableError,
    (503, "cmek_key_unreachable"): CMEKKeyUnreachableError,
    (503, "registration_pending"): RegistrationPendingError,
    (503, "storage_not_ready"): StorageNotReadyError,
    (503, "workspace_created_incomplete"): WorkspaceCreatedIncompleteError,
    (529, "compaction_unavailable"): CompactionUnavailableError,
    (529, "resumption_token_check_unavailable"): BetaResumptionTokenCheckUnavailableError,
}


def make_status_error(err_msg: str, *, body: object, response: httpx2.Response) -> APIStatusError:
    text = first_non_empty_string(extract_property(body, "error", "message"), body)
    details = extract_property(body, "error", "details") if text else None
    if text is None and body == "":
        err_msg = f"{response.status_code} status code (no body)"
    else:
        text = text or json.dumps(body, separators=(",", ":"), ensure_ascii=False)
        err_msg = f"{response.status_code} {text}" if response.status_code >= 400 else text

    values = {
        "error_code": first_non_empty_string(extract_property(body, "error", "details", "error_code")),
        "request_id": first_non_empty_string(response.headers.get("request-id"), extract_property(body, "request_id")),
        "path": response.request.url.raw_path.partition(b"?")[0].decode(),
        "type": first_non_empty_string(extract_property(body, "error", "type")),
    }
    items = ", ".join(f"{label}: {value}" for label, value in values.items() if value)
    err_msg = f"{err_msg} ({items})"

    if details is not None and (not is_mapping(details) or details.keys() - {"error_code"}):
        err_msg += "\n\n" + json.dumps(details, indent=2, ensure_ascii=False)

    error_class = (
        ERROR_CLASSES.get((response.status_code, extract_error_code(body)))
        or ERROR_CLASSES.get((response.status_code, None))
        or (InternalServerError if response.status_code >= 500 else APIStatusError)
    )
    return error_class(err_msg, response=response, body=body)


def first_non_empty_string(*values: object) -> str | None:
    return next((value for value in values if isinstance(value, str) and value), None)
