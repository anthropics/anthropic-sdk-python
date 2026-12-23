from typing import Union
from typing_extensions import Annotated, TypeAlias

from ..._models import UnionDiscriminator
from ..file_expired_error_details import FileExpiredErrorDetails
from .skill_name_taken_error_details import SkillNameTakenErrorDetails
from ..thread_not_found_error_details import ThreadNotFoundErrorDetails
from .cmek_key_disabled_error_details import CMEKKeyDisabledErrorDetails
from .cmek_not_approved_error_details import CMEKNotApprovedErrorDetails
from .storage_not_ready_error_details import StorageNotReadyErrorDetails
from ..tool_name_conflict_error_details import ToolNameConflictErrorDetails
from .ramp_limit_exceeded_error_details import RampLimitExceededErrorDetails
from .unsupported_charset_error_details import UnsupportedCharsetErrorDetails
from ..beta_storage_in_use_error_details import BetaStorageInUseErrorDetails
from ..rbac_role_not_found_error_details import RBACRoleNotFoundErrorDetails
from .cmek_key_unreachable_error_details import CMEKKeyUnreachableErrorDetails
from .organization_on_hold_error_details import OrganizationOnHoldErrorDetails
from ..file_not_downloadable_error_details import FileNotDownloadableErrorDetails
from ..media_download_failed_error_details import MediaDownloadFailedErrorDetails
from ..user_profile_required_error_details import UserProfileRequiredErrorDetails
from .inference_geo_required_error_details import InferenceGeoRequiredErrorDetails
from ..change_outcome_unknown_error_details import ChangeOutcomeUnknownErrorDetails
from ..compaction_unavailable_error_details import CompactionUnavailableErrorDetails
from ..storage_quota_exceeded_error_details import StorageQuotaExceededErrorDetails
from ..user_profile_not_found_error_details import UserProfileNotFoundErrorDetails
from .linked_billing_required_error_details import LinkedBillingRequiredErrorDetails
from ..beta_cmek_not_ruled_out_error_details import BetaCMEKNotRuledOutErrorDetails
from ..media_processing_failed_error_details import MediaProcessingFailedErrorDetails
from .cmek_context_unavailable_error_details import CMEKContextUnavailableErrorDetails
from .cmek_key_network_blocked_error_details import CMEKKeyNetworkBlockedErrorDetails
from ..organization.scan_failed_error_details import ScanFailedErrorDetails
from ..thread_already_continued_error_details import ThreadAlreadyContinuedErrorDetails
from .sandbox_egress_restricted_error_details import SandboxEgressRestrictedErrorDetails
from ..beta_credential_read_only_error_details import BetaCredentialReadOnlyErrorDetails
from ..beta_region_not_supported_error_details import BetaRegionNotSupportedErrorDetails
from ..beta_request_body_timeout_error_details import BetaRequestBodyTimeoutErrorDetails
from ..beta_storage_not_approved_error_details import BetaStorageNotApprovedErrorDetails
from ..org_member_limit_exceeded_error_details import OrgMemberLimitExceededErrorDetails
from ..organization.scan_pending_error_details import ScanPendingErrorDetails
from ..thread_continue_in_flight_error_details import ThreadContinueInFlightErrorDetails
from ..tool_reference_unresolved_error_details import ToolReferenceUnresolvedErrorDetails
from ..user_profile_not_billable_error_details import UserProfileNotBillableErrorDetails
from ..beta.beta_invalid_metadata_error_details import BetaInvalidMetadataErrorDetails
from ..compaction_block_ambiguous_error_details import CompactionBlockAmbiguousErrorDetails
from ..compaction_block_misplaced_error_details import CompactionBlockMisplacedErrorDetails
from ..compaction_incomplete_turn_error_details import CompactionIncompleteTurnErrorDetails
from ..image_dimensions_too_large_error_details import ImageDimensionsTooLargeErrorDetails
from ..thread_unsupported_request_error_details import ThreadUnsupportedRequestErrorDetails
from .claude_code_version_too_old_error_details import ClaudeCodeVersionTooOldErrorDetails
from ..beta.beta_approval_required_error_details import BetaApprovalRequiredErrorDetails
from ..beta.beta_invalid_tag_value_error_details import BetaInvalidTagValueErrorDetails
from ..beta_credential_host_in_use_error_details import BetaCredentialHostInUseErrorDetails
from ..beta_external_key_not_found_error_details import BetaExternalKeyNotFoundErrorDetails
from ..compaction_content_mismatch_error_details import CompactionContentMismatchErrorDetails
from ..organization.already_member_error_details import AlreadyMemberErrorDetails
from ..thread_fingerprint_mismatch_error_details import ThreadFingerprintMismatchErrorDetails
from .contract_spend_limit_reached_error_details import ContractSpendLimitReachedErrorDetails
from .enforced_spend_limit_reached_error_details import EnforcedSpendLimitReachedErrorDetails
from .parent_organization_required_error_details import ParentOrganizationRequiredErrorDetails
from ..beta_ip_not_in_allowed_range_error_details import BetaIPNotInAllowedRangeErrorDetails
from ..beta_mcp_server_name_invalid_error_details import BetaMCPServerNameInvalidErrorDetails
from ..compaction_signature_invalid_error_details import CompactionSignatureInvalidErrorDetails
from ..concurrent_membership_change_error_details import ConcurrentMembershipChangeErrorDetails
from ..document_text_limit_exceeded_error_details import DocumentTextLimitExceededErrorDetails
from .request_body_encoding_invalid_error_details import RequestBodyEncodingInvalidErrorDetails
from ..api_key_requester_unconfirmed_error_details import APIKeyRequesterUnconfirmedErrorDetails
from ..beta_credential_auth_required_error_details import BetaCredentialAuthRequiredErrorDetails
from ..beta_gcp_project_not_verified_error_details import BetaGCPProjectNotVerifiedErrorDetails
from ..available_tools_limit_exceeded_error_details import AvailableToolsLimitExceededErrorDetails
from ..beta.beta_environment_archived_error_details import BetaEnvironmentArchivedErrorDetails
from ..beta_credential_already_exists_error_details import BetaCredentialAlreadyExistsErrorDetails
from ..beta_credential_limit_exceeded_error_details import BetaCredentialLimitExceededErrorDetails
from ..organization.plugin_name_taken_error_details import PluginNameTakenErrorDetails
from .organization_type_not_supported_error_details import OrganizationTypeNotSupportedErrorDetails
from .organization_url_fetch_disabled_error_details import OrganizationURLFetchDisabledErrorDetails
from .workspace_human_review_disabled_error_details import WorkspaceHumanReviewDisabledErrorDetails
from ..beta.beta_environment_not_found_error_details import BetaEnvironmentNotFoundErrorDetails
from ..beta.beta_report_page_too_large_error_details import BetaReportPageTooLargeErrorDetails
from ..beta_cmek_operation_unsupported_error_details import BetaCMEKOperationUnsupportedErrorDetails
from ..beta_credential_host_restricted_error_details import BetaCredentialHostRestrictedErrorDetails
from ..compaction_nothing_to_summarize_error_details import CompactionNothingToSummarizeErrorDetails
from .organization_media_urls_disabled_error_details import OrganizationMediaURLsDisabledErrorDetails
from ..beta.beta_too_many_report_groups_error_details import BetaTooManyReportGroupsErrorDetails
from ..beta_credential_host_not_allowed_error_details import BetaCredentialHostNotAllowedErrorDetails
from ..beta_remote_sessions_not_enabled_error_details import BetaRemoteSessionsNotEnabledErrorDetails
from ..compaction_tool_changes_mismatch_error_details import CompactionToolChangesMismatchErrorDetails
from ..skill_read_blocked_undecryptable_error_details import SkillReadBlockedUndecryptableErrorDetails
from .request_body_encoding_unsupported_error_details import RequestBodyEncodingUnsupportedErrorDetails
from ..organization.external_key_changed_error_details import ExternalKeyChangedErrorDetails
from ..organization.key_profile_mismatch_error_details import KeyProfileMismatchErrorDetails
from ..organization.registration_pending_error_details import RegistrationPendingErrorDetails
from ..organization.user_profile_cleared_error_details import UserProfileClearedErrorDetails
from .claude_code_key_creator_not_member_error_details import ClaudeCodeKeyCreatorNotMemberErrorDetails
from .request_json_values_limit_exceeded_error_details import RequestJSONValuesLimitExceededErrorDetails
from ..beta.beta_resumption_token_invalid_error_details import BetaResumptionTokenInvalidErrorDetails
from ..organization.compliance_api_in_use_error_details import ComplianceAPIInUseErrorDetails
from ..organization.invite_already_exists_error_details import InviteAlreadyExistsErrorDetails
from ..beta.beta_organization_not_eligible_error_details import BetaOrganizationNotEligibleErrorDetails
from ..beta.beta_resumption_token_required_error_details import BetaResumptionTokenRequiredErrorDetails
from ..beta.beta_resumption_token_unusable_error_details import BetaResumptionTokenUnusableErrorDetails
from ..beta_external_key_provider_mismatch_error_details import BetaExternalKeyProviderMismatchErrorDetails
from ..compaction_too_many_tool_references_error_details import CompactionTooManyToolReferencesErrorDetails
from ..user_profile_billing_not_authorized_error_details import UserProfileBillingNotAuthorizedErrorDetails
from ..beta.beta_human_review_not_available_error_details import BetaHumanReviewNotAvailableErrorDetails
from ..beta.beta_invalid_config_type_change_error_details import BetaInvalidConfigTypeChangeErrorDetails
from ..beta.beta_legal_attestation_required_error_details import BetaLegalAttestationRequiredErrorDetails
from ..beta.beta_resumption_request_changed_error_details import BetaResumptionRequestChangedErrorDetails
from .request_body_too_large_after_decoding_error_details import RequestBodyTooLargeAfterDecodingErrorDetails
from ..beta.beta_environment_create_disabled_error_details import BetaEnvironmentCreateDisabledErrorDetails
from ..beta.beta_environment_update_disabled_error_details import BetaEnvironmentUpdateDisabledErrorDetails
from ..beta.organization.beta_bundle_on_call_error_details import BetaBundleOnCallErrorDetails
from ..beta.organization.beta_grant_required_error_details import BetaGrantRequiredErrorDetails
from ..organization.email_domain_not_allowed_error_details import EmailDomainNotAllowedErrorDetails
from ..organization.storage_profile_mismatch_error_details import StorageProfileMismatchErrorDetails
from ..beta_organization_mcp_servers_disabled_error_details import BetaOrganizationMCPServersDisabledErrorDetails
from ..beta_organization_not_enrolled_in_beta_error_details import BetaOrganizationNotEnrolledInBetaErrorDetails
from ..organization.baa_confirmation_required_error_details import BAAConfirmationRequiredErrorDetails
from ..organization.cannot_remove_last_member_error_details import CannotRemoveLastMemberErrorDetails
from ..schema_compilation_rate_limit_exceeded_error_details import SchemaCompilationRateLimitExceededErrorDetails
from .linked_organization_billing_unavailable_error_details import LinkedOrganizationBillingUnavailableErrorDetails
from .linked_organization_spend_limit_reached_error_details import LinkedOrganizationSpendLimitReachedErrorDetails
from ..beta.organization.beta_domain_read_only_error_details import BetaDomainReadOnlyErrorDetails
from ..organization.org_api_key_limit_exceeded_error_details import OrgAPIKeyLimitExceededErrorDetails
from ..organization.workspace_policy_violation_error_details import WorkspacePolicyViolationErrorDetails
from ..beta.organization.beta_block_not_removed_error_details import BetaBlockNotRemovedErrorDetails
from ..beta.organization.beta_ip_allowlist_busy_error_details import BetaIPAllowlistBusyErrorDetails
from ..beta.beta_authorization_check_unavailable_error_details import BetaAuthorizationCheckUnavailableErrorDetails
from ..beta.organization.beta_block_not_recorded_error_details import BetaBlockNotRecordedErrorDetails
from ..beta.organization.beta_repository_renamed_error_details import BetaRepositoryRenamedErrorDetails
from ..beta.organization.beta_unsupported_region_error_details import BetaUnsupportedRegionErrorDetails
from ..organization.workspace_created_incomplete_error_details import WorkspaceCreatedIncompleteErrorDetails
from ..beta.organization.beta_invalid_storage_arn_error_details import BetaInvalidStorageARNErrorDetails
from ..beta.organization.beta_repository_writable_error_details import BetaRepositoryWritableErrorDetails
from ..beta.organization.beta_too_many_connectors_error_details import BetaTooManyConnectorsErrorDetails
from ..beta.organization.apps.beta_unknown_tag_key_error_details import BetaUnknownTagKeyErrorDetails
from ..beta.organization.beta_cannot_sign_out_self_error_details import BetaCannotSignOutSelfErrorDetails
from ..beta.organization.beta_plugin_not_available_error_details import BetaPluginNotAvailableErrorDetails
from ..beta.organization.beta_provider_not_allowed_error_details import BetaProviderNotAllowedErrorDetails
from ..beta.organization.beta_rbac_group_not_found_error_details import BetaRBACGroupNotFoundErrorDetails
from ..beta.organization.beta_repository_read_only_error_details import BetaRepositoryReadOnlyErrorDetails
from ..organization.external_key_validation_failed_error_details import ExternalKeyValidationFailedErrorDetails
from ..organization.rbac_group_grants_owner_access_error_details import RBACGroupGrantsOwnerAccessErrorDetails
from ..beta.beta_resumption_token_check_unavailable_error_details import BetaResumptionTokenCheckUnavailableErrorDetails
from ..beta.organization.apps.beta_tag_key_archived_error_details import BetaTagKeyArchivedErrorDetails
from ..beta.organization.apps.beta_tag_key_not_list_error_details import BetaTagKeyNotListErrorDetails
from ..beta.organization.beta_api_key_scope_missing_error_details import BetaAPIKeyScopeMissingErrorDetails
from ..beta.organization.beta_bundle_limit_exceeded_error_details import BetaBundleLimitExceededErrorDetails
from ..beta.organization.beta_cannot_sign_out_owner_error_details import BetaCannotSignOutOwnerErrorDetails
from ..beta.organization.beta_connector_unavailable_error_details import BetaConnectorUnavailableErrorDetails
from ..beta.organization.beta_domain_already_exists_error_details import BetaDomainAlreadyExistsErrorDetails
from ..beta.organization.beta_domain_limit_exceeded_error_details import BetaDomainLimitExceededErrorDetails
from ..beta.organization.beta_plugin_limit_exceeded_error_details import BetaPluginLimitExceededErrorDetails
from ..organization.storage_attached_during_archive_error_details import StorageAttachedDuringArchiveErrorDetails
from ..organization.workspace_member_limit_exceeded_error_details import WorkspaceMemberLimitExceededErrorDetails
from ..beta.organization.beta_storage_not_attachable_error_details import BetaStorageNotAttachableErrorDetails
from ..organization.external_key_in_workspace_policy_error_details import ExternalKeyInWorkspacePolicyErrorDetails
from ..organization.workspace_api_key_limit_exceeded_error_details import WorkspaceAPIKeyLimitExceededErrorDetails
from ..beta.organization.apps.beta_tag_value_archived_error_details import BetaTagValueArchivedErrorDetails
from ..beta.organization.beta_external_storage_in_use_error_details import BetaExternalStorageInUseErrorDetails
from ..organization.external_key_validation_timed_out_error_details import ExternalKeyValidationTimedOutErrorDetails
from ..beta.organization.beta_connector_request_denied_error_details import BetaConnectorRequestDeniedErrorDetails
from ..beta.organization.beta_connector_requires_setup_error_details import BetaConnectorRequiresSetupErrorDetails
from ..beta.organization.beta_repository_not_available_error_details import BetaRepositoryNotAvailableErrorDetails
from ..beta.organization.beta_storage_capacity_reached_error_details import BetaStorageCapacityReachedErrorDetails
from ..beta.organization.beta_repository_limit_exceeded_error_details import BetaRepositoryLimitExceededErrorDetails
from ..organization.rbac_group_owner_access_unconfirmed_error_details import RBACGroupOwnerAccessUnconfirmedErrorDetails
from ..beta.organization.apps.beta_tag_value_not_on_list_error_details import BetaTagValueNotOnListErrorDetails
from ..beta.organization.beta_connector_request_approved_error_details import BetaConnectorRequestApprovedErrorDetails
from ..beta.organization.beta_storage_already_registered_error_details import BetaStorageAlreadyRegisteredErrorDetails
from ..beta.organization.beta_ip_allowlist_would_lock_out_error_details import BetaIPAllowlistWouldLockOutErrorDetails
from ..beta.organization.beta_storage_verification_failed_error_details import BetaStorageVerificationFailedErrorDetails
from ..beta.organization.beta_too_many_connector_requests_error_details import BetaTooManyConnectorRequestsErrorDetails
from ..beta.user_profiles.beta_eligibility_list_not_found_error_details import BetaEligibilityListNotFoundErrorDetails
from ..beta.organization.beta_connector_previously_removed_error_details import (
    BetaConnectorPreviouslyRemovedErrorDetails,
)
from ..beta.organization.beta_ip_allowlist_duplicate_range_error_details import (
    BetaIPAllowlistDuplicateRangeErrorDetails,
)
from ..beta.organization.beta_ip_allowlist_range_too_broad_error_details import BetaIPAllowlistRangeTooBroadErrorDetails
from ..beta.organization.beta_ip_allowlist_too_many_ranges_error_details import BetaIPAllowlistTooManyRangesErrorDetails
from ..beta.organization.beta_storage_attach_limit_reached_error_details import (
    BetaStorageAttachLimitReachedErrorDetails,
)
from ..beta.organization.beta_storage_changed_concurrently_error_details import (
    BetaStorageChangedConcurrentlyErrorDetails,
)
from ..beta.organization.beta_transcripts_storage_required_error_details import (
    BetaTranscriptsStorageRequiredErrorDetails,
)
from ..beta_gcp_project_controlled_by_another_organization_error_details import (
    BetaGCPProjectControlledByAnotherOrganizationErrorDetails,
)
from ..beta.environments.beta_heartbeat_precondition_failed_error_details import (
    BetaHeartbeatPreconditionFailedErrorDetails,
)
from ..beta.organization.beta_cannot_sign_out_primary_owner_error_details import (
    BetaCannotSignOutPrimaryOwnerErrorDetails,
)
from ..beta.organization.beta_claude_tag_writes_not_enabled_error_details import (
    BetaClaudeTagWritesNotEnabledErrorDetails,
)
from ..beta.organization.beta_ip_allowlist_changes_disabled_error_details import (
    BetaIPAllowlistChangesDisabledErrorDetails,
)
from ..beta.organization.beta_ip_allowlist_too_many_changes_error_details import (
    BetaIPAllowlistTooManyChangesErrorDetails,
)
from ..beta.organization.beta_ip_allowlist_version_mismatch_error_details import (
    BetaIPAllowlistVersionMismatchErrorDetails,
)
from ..beta.organization.beta_cannot_sign_out_managed_member_error_details import (
    BetaCannotSignOutManagedMemberErrorDetails,
)
from ..beta.organization.beta_external_storage_not_available_error_details import (
    BetaExternalStorageNotAvailableErrorDetails,
)
from ..beta.organization.beta_storage_profile_still_required_error_details import (
    BetaStorageProfileStillRequiredErrorDetails,
)
from ..beta.organization.beta_workspace_changed_concurrently_error_details import (
    BetaWorkspaceChangedConcurrentlyErrorDetails,
)
from ..beta.user_profiles.beta_eligibility_list_file_retired_error_details import (
    BetaEligibilityListFileRetiredErrorDetails,
)
from ..beta.organization.apps.beta_too_many_listed_tag_values_error_details import (
    BetaTooManyListedTagValuesErrorDetails,
)
from ..beta.organization.beta_bundle_attachment_not_supported_error_details import (
    BetaBundleAttachmentNotSupportedErrorDetails,
)
from ..beta.organization.beta_cannot_sign_out_membership_admin_error_details import (
    BetaCannotSignOutMembershipAdminErrorDetails,
)
from ..beta.organization.apps.beta_too_many_unlisted_tag_values_error_details import (
    BetaTooManyUnlistedTagValuesErrorDetails,
)
from ..beta.organization.beta_cannot_sign_out_privileged_member_error_details import (
    BetaCannotSignOutPrivilegedMemberErrorDetails,
)
from ..beta.organization.beta_claude_tag_credentials_not_enabled_error_details import (
    BetaClaudeTagCredentialsNotEnabledErrorDetails,
)
from ..organization.cannot_invite_emails_with_unverified_domains_error_details import (
    CannotInviteEmailsWithUnverifiedDomainsErrorDetails,
)
from ..beta.organization.beta_compliance_configuration_restricted_error_details import (
    BetaComplianceConfigurationRestrictedErrorDetails,
)
from ..beta.organization.beta_external_storage_in_workspace_policy_error_details import (
    BetaExternalStorageInWorkspacePolicyErrorDetails,
)
from ..beta.organization.claude_code.beta_cmek_feature_unsupported_error_details import (
    BetaCMEKFeatureUnsupportedErrorDetails,
)
from ..beta.organization.beta_human_review_on_with_external_storage_error_details import (
    BetaHumanReviewOnWithExternalStorageErrorDetails,
)
from ..beta.organization.beta_ip_allowlist_cannot_remove_last_range_error_details import (
    BetaIPAllowlistCannotRemoveLastRangeErrorDetails,
)
from ..beta.organization.beta_slack_channel_set_up_settings_refused_error_details import (
    BetaSlackChannelSetUpSettingsRefusedErrorDetails,
)
from ..beta.organization.beta_slack_channel_set_up_settings_conflict_error_details import (
    BetaSlackChannelSetUpSettingsConflictErrorDetails,
)
from ..beta.organization.beta_spend_limits_admin_api_writes_not_enabled_error_details import (
    BetaSpendLimitsAdminAPIWritesNotEnabledErrorDetails,
)
from ..beta.organization.beta_organization_level_scoped_api_key_required_error_details import (
    BetaOrganizationLevelScopedAPIKeyRequiredErrorDetails,
)
from ..beta.organization.beta_slack_channel_set_up_environment_not_found_error_details import (
    BetaSlackChannelSetUpEnvironmentNotFoundErrorDetails,
)
from ..beta.organization.claude_code.beta_rbac_group_order_limit_exceeded_error_details import (
    BetaRBACGroupOrderLimitExceededErrorDetails,
)
from ..beta.organization.claude_code.beta_settings_history_limit_exceeded_error_details import (
    BetaSettingsHistoryLimitExceededErrorDetails,
)
from ..beta.organization.claude_code.beta_settings_document_limit_exceeded_error_details import (
    BetaSettingsDocumentLimitExceededErrorDetails,
)
from ..beta.organization.claude_code.beta_rbac_group_managed_settings_not_found_error_details import (
    BetaRBACGroupManagedSettingsNotFoundErrorDetails,
)

__all__ = ["ErrorDetails"]

ErrorDetails: TypeAlias = Annotated[
    Union[
        AvailableToolsLimitExceededErrorDetails,
        ClaudeCodeKeyCreatorNotMemberErrorDetails,
        ClaudeCodeVersionTooOldErrorDetails,
        CMEKKeyDisabledErrorDetails,
        CMEKKeyNetworkBlockedErrorDetails,
        CMEKNotApprovedErrorDetails,
        CompactionBlockAmbiguousErrorDetails,
        CompactionBlockMisplacedErrorDetails,
        CompactionContentMismatchErrorDetails,
        CompactionIncompleteTurnErrorDetails,
        CompactionNothingToSummarizeErrorDetails,
        CompactionSignatureInvalidErrorDetails,
        CompactionTooManyToolReferencesErrorDetails,
        CompactionToolChangesMismatchErrorDetails,
        ImageDimensionsTooLargeErrorDetails,
        InferenceGeoRequiredErrorDetails,
        MediaDownloadFailedErrorDetails,
        MediaProcessingFailedErrorDetails,
        OrganizationOnHoldErrorDetails,
        OrganizationURLFetchDisabledErrorDetails,
        RequestBodyEncodingInvalidErrorDetails,
        RequestBodyEncodingUnsupportedErrorDetails,
        RequestJSONValuesLimitExceededErrorDetails,
        ThreadAlreadyContinuedErrorDetails,
        ThreadContinueInFlightErrorDetails,
        ThreadFingerprintMismatchErrorDetails,
        ThreadUnsupportedRequestErrorDetails,
        ToolNameConflictErrorDetails,
        ToolReferenceUnresolvedErrorDetails,
        UserProfileRequiredErrorDetails,
        LinkedOrganizationBillingUnavailableErrorDetails,
        LinkedOrganizationSpendLimitReachedErrorDetails,
        LinkedBillingRequiredErrorDetails,
        OrganizationMediaURLsDisabledErrorDetails,
        UserProfileBillingNotAuthorizedErrorDetails,
        UserProfileNotBillableErrorDetails,
        ThreadNotFoundErrorDetails,
        SkillReadBlockedUndecryptableErrorDetails,
        RequestBodyTooLargeAfterDecodingErrorDetails,
        ContractSpendLimitReachedErrorDetails,
        EnforcedSpendLimitReachedErrorDetails,
        RampLimitExceededErrorDetails,
        SchemaCompilationRateLimitExceededErrorDetails,
        CMEKKeyUnreachableErrorDetails,
        StorageNotReadyErrorDetails,
        CompactionUnavailableErrorDetails,
        DocumentTextLimitExceededErrorDetails,
        WorkspaceHumanReviewDisabledErrorDetails,
        StorageQuotaExceededErrorDetails,
        FileNotDownloadableErrorDetails,
        FileExpiredErrorDetails,
        CMEKContextUnavailableErrorDetails,
        OrgAPIKeyLimitExceededErrorDetails,
        WorkspaceAPIKeyLimitExceededErrorDetails,
        APIKeyRequesterUnconfirmedErrorDetails,
        SandboxEgressRestrictedErrorDetails,
        UserProfileNotFoundErrorDetails,
        ExternalKeyInWorkspacePolicyErrorDetails,
        AlreadyMemberErrorDetails,
        CannotInviteEmailsWithUnverifiedDomainsErrorDetails,
        EmailDomainNotAllowedErrorDetails,
        InviteAlreadyExistsErrorDetails,
        OrgMemberLimitExceededErrorDetails,
        RBACGroupGrantsOwnerAccessErrorDetails,
        RBACGroupOwnerAccessUnconfirmedErrorDetails,
        CannotRemoveLastMemberErrorDetails,
        ConcurrentMembershipChangeErrorDetails,
        ExternalKeyValidationFailedErrorDetails,
        ExternalKeyValidationTimedOutErrorDetails,
        KeyProfileMismatchErrorDetails,
        WorkspacePolicyViolationErrorDetails,
        ExternalKeyChangedErrorDetails,
        WorkspaceCreatedIncompleteErrorDetails,
        BAAConfirmationRequiredErrorDetails,
        StorageProfileMismatchErrorDetails,
        UserProfileClearedErrorDetails,
        ChangeOutcomeUnknownErrorDetails,
        StorageAttachedDuringArchiveErrorDetails,
        WorkspaceMemberLimitExceededErrorDetails,
        ComplianceAPIInUseErrorDetails,
        OrganizationTypeNotSupportedErrorDetails,
        ParentOrganizationRequiredErrorDetails,
        RBACRoleNotFoundErrorDetails,
        UnsupportedCharsetErrorDetails,
        PluginNameTakenErrorDetails,
        SkillNameTakenErrorDetails,
        RegistrationPendingErrorDetails,
        ScanFailedErrorDetails,
        ScanPendingErrorDetails,
        BetaMCPServerNameInvalidErrorDetails,
        BetaResumptionRequestChangedErrorDetails,
        BetaResumptionTokenInvalidErrorDetails,
        BetaResumptionTokenRequiredErrorDetails,
        BetaResumptionTokenUnusableErrorDetails,
        BetaOrganizationMCPServersDisabledErrorDetails,
        BetaResumptionTokenCheckUnavailableErrorDetails,
        BetaEnvironmentCreateDisabledErrorDetails,
        BetaEnvironmentArchivedErrorDetails,
        BetaInvalidConfigTypeChangeErrorDetails,
        BetaEnvironmentUpdateDisabledErrorDetails,
        BetaHeartbeatPreconditionFailedErrorDetails,
        BetaInvalidMetadataErrorDetails,
        BetaAuthorizationCheckUnavailableErrorDetails,
        BetaEligibilityListNotFoundErrorDetails,
        BetaEligibilityListFileRetiredErrorDetails,
        BetaGrantRequiredErrorDetails,
        BetaOrganizationNotEligibleErrorDetails,
        BetaProviderNotAllowedErrorDetails,
        BetaUnsupportedRegionErrorDetails,
        BetaStorageAlreadyRegisteredErrorDetails,
        BetaInvalidStorageARNErrorDetails,
        BetaExternalStorageInUseErrorDetails,
        BetaExternalStorageInWorkspacePolicyErrorDetails,
        BetaStorageVerificationFailedErrorDetails,
        BetaExternalKeyNotFoundErrorDetails,
        BetaExternalKeyProviderMismatchErrorDetails,
        BetaGCPProjectNotVerifiedErrorDetails,
        BetaRegionNotSupportedErrorDetails,
        BetaStorageNotApprovedErrorDetails,
        BetaGCPProjectControlledByAnotherOrganizationErrorDetails,
        BetaStorageInUseErrorDetails,
        BetaCannotSignOutPrimaryOwnerErrorDetails,
        BetaCannotSignOutSelfErrorDetails,
        BetaOrganizationNotEnrolledInBetaErrorDetails,
        BetaCannotSignOutManagedMemberErrorDetails,
        BetaCannotSignOutMembershipAdminErrorDetails,
        BetaCannotSignOutOwnerErrorDetails,
        BetaCannotSignOutPrivilegedMemberErrorDetails,
        BetaApprovalRequiredErrorDetails,
        BetaExternalStorageNotAvailableErrorDetails,
        BetaHumanReviewNotAvailableErrorDetails,
        BetaHumanReviewOnWithExternalStorageErrorDetails,
        BetaStorageCapacityReachedErrorDetails,
        BetaStorageNotAttachableErrorDetails,
        BetaTranscriptsStorageRequiredErrorDetails,
        BetaStorageAttachLimitReachedErrorDetails,
        BetaStorageProfileStillRequiredErrorDetails,
        BetaStorageChangedConcurrentlyErrorDetails,
        BetaWorkspaceChangedConcurrentlyErrorDetails,
        BetaIPNotInAllowedRangeErrorDetails,
        BetaIPAllowlistCannotRemoveLastRangeErrorDetails,
        BetaIPAllowlistDuplicateRangeErrorDetails,
        BetaIPAllowlistRangeTooBroadErrorDetails,
        BetaIPAllowlistTooManyChangesErrorDetails,
        BetaIPAllowlistTooManyRangesErrorDetails,
        BetaIPAllowlistWouldLockOutErrorDetails,
        BetaIPAllowlistChangesDisabledErrorDetails,
        BetaIPAllowlistBusyErrorDetails,
        BetaIPAllowlistVersionMismatchErrorDetails,
        BetaReportPageTooLargeErrorDetails,
        BetaTooManyReportGroupsErrorDetails,
        BetaSpendLimitsAdminAPIWritesNotEnabledErrorDetails,
        BetaTooManyConnectorsErrorDetails,
        BetaTooManyConnectorRequestsErrorDetails,
        BetaConnectorPreviouslyRemovedErrorDetails,
        BetaConnectorRequestDeniedErrorDetails,
        BetaConnectorRequiresSetupErrorDetails,
        BetaConnectorUnavailableErrorDetails,
        BetaLegalAttestationRequiredErrorDetails,
        BetaBlockNotRemovedErrorDetails,
        BetaConnectorRequestApprovedErrorDetails,
        BetaBlockNotRecordedErrorDetails,
        BetaTagKeyNotListErrorDetails,
        BetaInvalidTagValueErrorDetails,
        BetaTagKeyArchivedErrorDetails,
        BetaTooManyListedTagValuesErrorDetails,
        BetaTagValueArchivedErrorDetails,
        BetaTagValueNotOnListErrorDetails,
        BetaTooManyUnlistedTagValuesErrorDetails,
        BetaUnknownTagKeyErrorDetails,
        BetaRequestBodyTimeoutErrorDetails,
        BetaSettingsDocumentLimitExceededErrorDetails,
        BetaSettingsHistoryLimitExceededErrorDetails,
        BetaCMEKFeatureUnsupportedErrorDetails,
        BetaRBACGroupManagedSettingsNotFoundErrorDetails,
        BetaRBACGroupOrderLimitExceededErrorDetails,
        BetaRBACGroupNotFoundErrorDetails,
        BetaSlackChannelSetUpSettingsRefusedErrorDetails,
        BetaAPIKeyScopeMissingErrorDetails,
        BetaClaudeTagWritesNotEnabledErrorDetails,
        BetaComplianceConfigurationRestrictedErrorDetails,
        BetaOrganizationLevelScopedAPIKeyRequiredErrorDetails,
        BetaEnvironmentNotFoundErrorDetails,
        BetaSlackChannelSetUpEnvironmentNotFoundErrorDetails,
        BetaSlackChannelSetUpSettingsConflictErrorDetails,
        BetaBundleLimitExceededErrorDetails,
        BetaCMEKNotRuledOutErrorDetails,
        BetaCMEKOperationUnsupportedErrorDetails,
        BetaRemoteSessionsNotEnabledErrorDetails,
        BetaBundleAttachmentNotSupportedErrorDetails,
        BetaBundleOnCallErrorDetails,
        BetaPluginLimitExceededErrorDetails,
        BetaPluginNotAvailableErrorDetails,
        BetaRepositoryLimitExceededErrorDetails,
        BetaRepositoryNotAvailableErrorDetails,
        BetaRepositoryReadOnlyErrorDetails,
        BetaRepositoryRenamedErrorDetails,
        BetaRepositoryWritableErrorDetails,
        BetaCredentialAuthRequiredErrorDetails,
        BetaCredentialHostNotAllowedErrorDetails,
        BetaCredentialHostRestrictedErrorDetails,
        BetaCredentialLimitExceededErrorDetails,
        BetaCredentialAlreadyExistsErrorDetails,
        BetaCredentialHostInUseErrorDetails,
        BetaCredentialReadOnlyErrorDetails,
        BetaClaudeTagCredentialsNotEnabledErrorDetails,
        BetaDomainLimitExceededErrorDetails,
        BetaDomainAlreadyExistsErrorDetails,
        BetaDomainReadOnlyErrorDetails,
    ],
    UnionDiscriminator("error_code"),
]
