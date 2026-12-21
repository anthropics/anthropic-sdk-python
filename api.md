# Shared Types

```python
from anthropic.types import (
    APIErrorObject,
    AuthenticationErrorObject,
    BillingErrorObject,
    ClaudeCodeKeyCreatorNotMemberErrorDetails,
    ClaudeCodeVersionTooOldErrorDetails,
    CMEKContextUnavailableErrorDetails,
    CMEKKeyDisabledErrorDetails,
    CMEKKeyNetworkBlockedErrorDetails,
    CMEKKeyUnreachableErrorDetails,
    CMEKNotApprovedErrorDetails,
    ContractSpendLimitReachedErrorDetails,
    EnforcedSpendLimitReachedErrorDetails,
    ErrorDetails,
    ErrorObject,
    ErrorResponse,
    ErrorType,
    GatewayTimeoutErrorObject,
    InferenceGeoRequiredErrorDetails,
    InvalidRequestErrorObject,
    LinkedBillingRequiredErrorDetails,
    LinkedOrganizationBillingUnavailableErrorDetails,
    LinkedOrganizationSpendLimitReachedErrorDetails,
    NotFoundErrorObject,
    OrganizationMediaURLsDisabledErrorDetails,
    OrganizationOnHoldErrorDetails,
    OrganizationTypeNotSupportedErrorDetails,
    OrganizationURLFetchDisabledErrorDetails,
    OverloadedErrorObject,
    ParentOrganizationRequiredErrorDetails,
    PermissionErrorObject,
    RampLimitExceededErrorDetails,
    RateLimitErrorObject,
    RequestBodyEncodingInvalidErrorDetails,
    RequestBodyEncodingUnsupportedErrorDetails,
    RequestBodyTooLargeAfterDecodingErrorDetails,
    RequestJSONValuesLimitExceededErrorDetails,
    SandboxEgressRestrictedErrorDetails,
    SkillNameTakenErrorDetails,
    StorageNotReadyErrorDetails,
    UnsupportedCharsetErrorDetails,
    WorkspaceHumanReviewDisabledErrorDetails,
    AuthenticationError,
    InvalidRequestError,
    BillingError,
    GatewayTimeoutError,
    NotFoundError,
    OverloadedError,
    PermissionError,
    RateLimitError,
    ClaudeCodeKeyCreatorNotMemberError,
    ClaudeCodeVersionTooOldError,
    CMEKKeyDisabledError,
    CMEKKeyNetworkBlockedError,
    CMEKNotApprovedError,
    InferenceGeoRequiredError,
    OrganizationOnHoldError,
    OrganizationTypeNotSupportedError,
    OrganizationURLFetchDisabledError,
    ParentOrganizationRequiredError,
    RequestBodyEncodingInvalidError,
    RequestBodyEncodingUnsupportedError,
    RequestJSONValuesLimitExceededError,
    UnsupportedCharsetError,
    WorkspaceHumanReviewDisabledError,
    LinkedOrganizationBillingUnavailableError,
    LinkedOrganizationSpendLimitReachedError,
    LinkedBillingRequiredError,
    OrganizationMediaURLsDisabledError,
    SandboxEgressRestrictedError,
    SkillNameTakenError,
    RequestBodyTooLargeAfterDecodingError,
    ContractSpendLimitReachedError,
    EnforcedSpendLimitReachedError,
    RampLimitExceededError,
    CMEKContextUnavailableError,
    CMEKKeyUnreachableError,
    StorageNotReadyError,
)
```

# Messages

Types:

```python
from anthropic.types import (
    AssistantMessageParam,
    AvailableToolsLimitExceededErrorDetails,
    Base64ImageSourceParam,
    Base64PDFSource,
    Base64PDFSourceParam,
    BashCodeExecutionOutputBlock,
    BashCodeExecutionOutputBlockParam,
    BashCodeExecutionResultBlock,
    BashCodeExecutionResultBlockParam,
    BashCodeExecutionToolResultBlock,
    BashCodeExecutionToolResultBlockParam,
    BashCodeExecutionToolResultErrorCode,
    BashCodeExecutionToolResultErrorObject,
    BashCodeExecutionToolResultErrorParam,
    BrowserClickTarget,
    BrowserCloseTabConfigParam,
    BrowserCloseTabInput,
    BrowserCloseTabToolUseBlock,
    BrowserCoordinateTarget,
    BrowserDoubleClickConfigParam,
    BrowserDoubleClickInput,
    BrowserDoubleClickToolUseBlock,
    BrowserFileUploadConfigParam,
    BrowserFileUploadInput,
    BrowserFileUploadToolUseBlock,
    BrowserFindConfigParam,
    BrowserFindInput,
    BrowserFindToolUseBlock,
    BrowserFormInputConfigParam,
    BrowserFormInputInput,
    BrowserFormInputToolUseBlock,
    BrowserFormInputValue,
    BrowserGetPageTextConfigParam,
    BrowserGetPageTextInput,
    BrowserGetPageTextToolUseBlock,
    BrowserHoldKeyConfigParam,
    BrowserHoldKeyInput,
    BrowserHoldKeyToolUseBlock,
    BrowserHoverConfigParam,
    BrowserHoverInput,
    BrowserHoverToolUseBlock,
    BrowserJavascriptExecConfigParam,
    BrowserJavascriptExecInput,
    BrowserJavascriptExecToolUseBlock,
    BrowserKeyConfigParam,
    BrowserKeyInput,
    BrowserKeyToolUseBlock,
    BrowserLeftClickConfigParam,
    BrowserLeftClickDragConfigParam,
    BrowserLeftClickDragInput,
    BrowserLeftClickDragToolUseBlock,
    BrowserLeftClickInput,
    BrowserLeftClickToolUseBlock,
    BrowserLeftMouseDownConfigParam,
    BrowserLeftMouseDownInput,
    BrowserLeftMouseDownToolUseBlock,
    BrowserLeftMouseUpConfigParam,
    BrowserLeftMouseUpInput,
    BrowserLeftMouseUpToolUseBlock,
    BrowserListTabsConfigParam,
    BrowserListTabsInput,
    BrowserListTabsToolUseBlock,
    BrowserMemberInput,
    BrowserMemberName,
    BrowserMiddleClickConfigParam,
    BrowserMiddleClickInput,
    BrowserMiddleClickToolUseBlock,
    BrowserMouseMoveConfigParam,
    BrowserMouseMoveInput,
    BrowserMouseMoveToolUseBlock,
    BrowserNavigateConfigParam,
    BrowserNavigateInput,
    BrowserNavigateToolUseBlock,
    BrowserNewTabConfigParam,
    BrowserNewTabInput,
    BrowserNewTabToolUseBlock,
    BrowserReadConsoleConfigParam,
    BrowserReadConsoleInput,
    BrowserReadConsoleToolUseBlock,
    BrowserReadNetworkConfigParam,
    BrowserReadNetworkInput,
    BrowserReadNetworkToolUseBlock,
    BrowserReadPageConfigParam,
    BrowserReadPageFilter,
    BrowserReadPageInput,
    BrowserReadPageToolUseBlock,
    BrowserRefTarget,
    BrowserRightClickConfigParam,
    BrowserRightClickInput,
    BrowserRightClickToolUseBlock,
    BrowserScreenshotConfigParam,
    BrowserScreenshotInput,
    BrowserScreenshotToolUseBlock,
    BrowserScrollConfigParam,
    BrowserScrollDirection,
    BrowserScrollInput,
    BrowserScrollToConfigParam,
    BrowserScrollToInput,
    BrowserScrollToToolUseBlock,
    BrowserScrollToolUseBlock,
    BrowserStateBlockParam,
    BrowserStateChangeParam,
    BrowserStateChangeDownloadCompletedParam,
    BrowserStateChangeDownloadFailedParam,
    BrowserStateChangeDownloadStartedParam,
    BrowserStateChangeTabOpenedParam,
    BrowserStateTabEntryParam,
    BrowserSwitchTabConfigParam,
    BrowserSwitchTabInput,
    BrowserSwitchTabToolUseBlock,
    BrowserToolUseBlock,
    BrowserToolset20260801Param,
    BrowserToolsetConfigsParam,
    BrowserTripleClickConfigParam,
    BrowserTripleClickInput,
    BrowserTripleClickToolUseBlock,
    BrowserTypeConfigParam,
    BrowserTypeInput,
    BrowserTypeToolUseBlock,
    BrowserWaitConfigParam,
    BrowserWaitInput,
    BrowserWaitToolUseBlock,
    BrowserZoomConfigParam,
    BrowserZoomInput,
    BrowserZoomToolUseBlock,
    CacheControlEphemeralParam,
    CacheCreation,
    CacheMissMessagesChanged,
    CacheMissModelChanged,
    CacheMissPreviousMessageNotFound,
    CacheMissReason,
    CacheMissSystemChanged,
    CacheMissToolsChanged,
    CacheMissUnavailable,
    CitationCharLocation,
    CitationCharLocationParam,
    CitationContentBlockLocation,
    CitationContentBlockLocationParam,
    CitationPageLocation,
    CitationPageLocationParam,
    CitationSearchResultLocationParam,
    CitationWebSearchResultLocationParam,
    CitationsConfig,
    CitationsConfigParam,
    CitationsDelta,
    CitationsSearchResultLocation,
    CitationsWebSearchResultLocation,
    CodeExecutionOutputBlock,
    CodeExecutionOutputBlockParam,
    CodeExecutionResultBlock,
    CodeExecutionResultBlockParam,
    CodeExecutionTool20250522Param,
    CodeExecutionTool20250825Param,
    CodeExecutionTool20260120Param,
    CodeExecutionTool20260521Param,
    CodeExecutionToolResultBlock,
    CodeExecutionToolResultBlockContent,
    CodeExecutionToolResultBlockParam,
    CodeExecutionToolResultBlockParamContentParam,
    CodeExecutionToolResultErrorCode,
    CodeExecutionToolResultErrorObject,
    CodeExecutionToolResultErrorParam,
    CompactionBlockAmbiguousErrorDetails,
    CompactionBlockMisplacedErrorDetails,
    CompactionContentMismatchErrorDetails,
    CompactionIncompleteTurnErrorDetails,
    CompactionNothingToSummarizeErrorDetails,
    CompactionSignatureInvalidErrorDetails,
    CompactionTooManyToolReferencesErrorDetails,
    CompactionToolChangesMismatchErrorDetails,
    CompactionUnavailableErrorDetails,
    ComputerCursorPositionConfigParam,
    ComputerCursorPositionInput,
    ComputerCursorPositionToolUseBlock,
    ComputerDoubleClickConfigParam,
    ComputerDoubleClickInput,
    ComputerDoubleClickToolUseBlock,
    ComputerHoldKeyConfigParam,
    ComputerHoldKeyInput,
    ComputerHoldKeyToolUseBlock,
    ComputerKeyConfigParam,
    ComputerKeyInput,
    ComputerKeyToolUseBlock,
    ComputerLeftClickConfigParam,
    ComputerLeftClickDragConfigParam,
    ComputerLeftClickDragInput,
    ComputerLeftClickDragToolUseBlock,
    ComputerLeftClickInput,
    ComputerLeftClickToolUseBlock,
    ComputerLeftMouseDownConfigParam,
    ComputerLeftMouseDownInput,
    ComputerLeftMouseDownToolUseBlock,
    ComputerLeftMouseUpConfigParam,
    ComputerLeftMouseUpInput,
    ComputerLeftMouseUpToolUseBlock,
    ComputerMemberInput,
    ComputerMemberName,
    ComputerMiddleClickConfigParam,
    ComputerMiddleClickInput,
    ComputerMiddleClickToolUseBlock,
    ComputerMouseMoveConfigParam,
    ComputerMouseMoveInput,
    ComputerMouseMoveToolUseBlock,
    ComputerRightClickConfigParam,
    ComputerRightClickInput,
    ComputerRightClickToolUseBlock,
    ComputerScreenshotConfigParam,
    ComputerScreenshotInput,
    ComputerScreenshotToolUseBlock,
    ComputerScrollConfigParam,
    ComputerScrollDirection,
    ComputerScrollInput,
    ComputerScrollToolUseBlock,
    ComputerToolUseBlock,
    ComputerToolset20260801Param,
    ComputerToolsetConfigsParam,
    ComputerTripleClickConfigParam,
    ComputerTripleClickInput,
    ComputerTripleClickToolUseBlock,
    ComputerTypeConfigParam,
    ComputerTypeInput,
    ComputerTypeToolUseBlock,
    ComputerWaitConfigParam,
    ComputerWaitInput,
    ComputerWaitToolUseBlock,
    ComputerZoomConfigParam,
    ComputerZoomInput,
    ComputerZoomToolUseBlock,
    Container,
    ContainerParams,
    ContainerSkill,
    ContainerUploadBlock,
    ContainerUploadBlockParam,
    ContentBlock,
    ContentBlockParam,
    ContentBlockSourceParam,
    ContentBlockSourceContentParam,
    Diagnostics,
    DiagnosticsParam,
    DirectCaller,
    DirectCallerParam,
    DocumentBlock,
    DocumentBlockParam,
    DocumentTextLimitExceededErrorDetails,
    EncryptedCodeExecutionResultBlock,
    EncryptedCodeExecutionResultBlockParam,
    FileDocumentSourceParam,
    FileImageSourceParam,
    ImageBlockParam,
    ImageDimensionsTooLargeErrorDetails,
    ImageTransformationsParam,
    InputJSONDelta,
    JSONOutputFormatParam,
    MediaDownloadFailedErrorDetails,
    MediaProcessingFailedErrorDetails,
    MemoryTool20250818Param,
    Message,
    MessageContentParam,
    MessageCountTokensToolParam,
    MessageCreateParamsContainerParam,
    MessageDeltaUsage,
    MessageParam,
    MessageTokensCount,
    MetadataParam,
    Model,
    ModelParam,
    OutputConfigParam,
    OutputTokensDetails,
    PlainTextSource,
    PlainTextSourceParam,
    RawContentBlockDelta,
    RawContentBlockDeltaEvent,
    RawContentBlockStartEvent,
    RawContentBlockStopEvent,
    RawMessageDeltaEvent,
    RawMessageStartEvent,
    RawMessageStopEvent,
    RawMessageStreamEvent,
    RedactedThinkingBlock,
    RedactedThinkingBlockParam,
    RefusalStopDetails,
    SchemaCompilationRateLimitExceededErrorDetails,
    SearchResultBlockParam,
    ServerToolCaller,
    ServerToolCallerParam,
    ServerToolCaller20260120,
    ServerToolCaller20260120Param,
    ServerToolUsage,
    ServerToolUseBlock,
    ServerToolUseBlockParam,
    SignatureDelta,
    SkillParams,
    StopReason,
    SystemMessageParam,
    TextBlock,
    TextBlockParam,
    TextCitation,
    TextCitationParam,
    TextDelta,
    TextEditorCodeExecutionCreateResultBlock,
    TextEditorCodeExecutionCreateResultBlockParam,
    TextEditorCodeExecutionStrReplaceResultBlock,
    TextEditorCodeExecutionStrReplaceResultBlockParam,
    TextEditorCodeExecutionToolResultBlock,
    TextEditorCodeExecutionToolResultBlockParam,
    TextEditorCodeExecutionToolResultErrorCode,
    TextEditorCodeExecutionToolResultErrorObject,
    TextEditorCodeExecutionToolResultErrorParam,
    TextEditorCodeExecutionViewResultBlock,
    TextEditorCodeExecutionViewResultBlockParam,
    ThinkingBlock,
    ThinkingBlockParam,
    ThinkingConfigAdaptiveParam,
    ThinkingConfigBetweenToolsParam,
    ThinkingConfigDisabledParam,
    ThinkingConfigEnabledParam,
    ThinkingConfigParam,
    ThinkingDelta,
    ThreadAlreadyContinuedErrorDetails,
    ThreadContinueInFlightErrorDetails,
    ThreadFingerprintMismatchErrorDetails,
    ThreadNotFoundErrorDetails,
    ThreadUnsupportedFeatureName,
    ThreadUnsupportedRequestErrorDetails,
    ToolParam,
    ToolBash20250124Param,
    ToolChoiceParam,
    ToolChoiceAnyParam,
    ToolChoiceAutoParam,
    ToolChoiceNoneParam,
    ToolChoiceToolParam,
    ToolNameConflictErrorDetails,
    ToolReferenceBlock,
    ToolReferenceBlockParam,
    ToolReferenceUnresolvedErrorDetails,
    ToolResultBlockParam,
    ToolSearchToolBm25_20251119Param,
    ToolSearchToolRegex20251119Param,
    ToolSearchToolResultBlock,
    ToolSearchToolResultBlockParam,
    ToolSearchToolResultErrorCode,
    ToolSearchToolResultErrorObject,
    ToolSearchToolResultErrorParam,
    ToolSearchToolSearchResultBlock,
    ToolSearchToolSearchResultBlockParam,
    ToolTextEditor20250124Param,
    ToolTextEditor20250429Param,
    ToolTextEditor20250728Param,
    ToolUnionParam,
    ToolUseBlock,
    ToolUseBlockParam,
    ToolUseCaller,
    ToolsetToolUseBlock,
    URLImageSourceParam,
    URLPDFSourceParam,
    Usage,
    UserLocationParam,
    UserMessageParam,
    WaitTool20261101Param,
    WebFetchBlock,
    WebFetchBlockParam,
    WebFetchTool20250910Param,
    WebFetchTool20260209Param,
    WebFetchTool20260309Param,
    WebFetchTool20260318Param,
    WebFetchToolResultBlock,
    WebFetchToolResultBlockParam,
    WebFetchToolResultErrorBlock,
    WebFetchToolResultErrorBlockParam,
    WebFetchToolResultErrorCode,
    WebFetchURLSourceAllParam,
    WebFetchURLSourceExceptParam,
    WebFetchURLSourceNoneParam,
    WebFetchURLSourceOnlyParam,
    WebFetchURLSourceToolReferenceParam,
    WebFetchURLSourcesParam,
    WebSearchResultBlock,
    WebSearchResultBlockParam,
    WebSearchTool20250305Param,
    WebSearchTool20260209Param,
    WebSearchTool20260318Param,
    WebSearchToolRequestErrorObjectParam,
    WebSearchToolResultBlock,
    WebSearchToolResultBlockContent,
    WebSearchToolResultBlockParam,
    WebSearchToolResultBlockParamContentParam,
    WebSearchToolResultErrorCode,
    WebSearchToolResultErrorObject,
    MessageStreamEvent,
    MessageStartEvent,
    MessageDeltaEvent,
    MessageStopEvent,
    ContentBlockStartEvent,
    ContentBlockDeltaEvent,
    ContentBlockStopEvent,
    WebSearchToolResultError,
    WebSearchToolRequestErrorParam,
    CodeExecutionToolResultError,
    BashCodeExecutionToolResultError,
    TextEditorCodeExecutionToolResultError,
    ToolSearchToolResultError,
    ResponseToolUseBlockUnion,
    ResponseBrowserToolUseBlock,
    ResponseBrowserCloseTabToolUseBlock,
    ResponseBrowserDoubleClickToolUseBlock,
    ResponseBrowserFileUploadToolUseBlock,
    ResponseBrowserFindToolUseBlock,
    ResponseBrowserFormInputToolUseBlock,
    ResponseBrowserGetPageTextToolUseBlock,
    ResponseBrowserHoldKeyToolUseBlock,
    ResponseBrowserHoverToolUseBlock,
    ResponseBrowserJavascriptExecToolUseBlock,
    ResponseBrowserKeyToolUseBlock,
    ResponseBrowserLeftClickDragToolUseBlock,
    ResponseBrowserLeftClickToolUseBlock,
    ResponseBrowserLeftMouseDownToolUseBlock,
    ResponseBrowserLeftMouseUpToolUseBlock,
    ResponseBrowserListTabsToolUseBlock,
    ResponseBrowserMiddleClickToolUseBlock,
    ResponseBrowserMouseMoveToolUseBlock,
    ResponseBrowserNavigateToolUseBlock,
    ResponseBrowserNewTabToolUseBlock,
    ResponseBrowserReadConsoleToolUseBlock,
    ResponseBrowserReadNetworkToolUseBlock,
    ResponseBrowserReadPageToolUseBlock,
    ResponseBrowserRightClickToolUseBlock,
    ResponseBrowserScreenshotToolUseBlock,
    ResponseBrowserScrollToToolUseBlock,
    ResponseBrowserScrollToolUseBlock,
    ResponseBrowserSwitchTabToolUseBlock,
    ResponseBrowserTripleClickToolUseBlock,
    ResponseBrowserTypeToolUseBlock,
    ResponseBrowserWaitToolUseBlock,
    ResponseBrowserZoomToolUseBlock,
    ResponseComputerToolUseBlock,
    ResponseComputerCursorPositionToolUseBlock,
    ResponseComputerDoubleClickToolUseBlock,
    ResponseComputerHoldKeyToolUseBlock,
    ResponseComputerKeyToolUseBlock,
    ResponseComputerLeftClickDragToolUseBlock,
    ResponseComputerLeftClickToolUseBlock,
    ResponseComputerLeftMouseDownToolUseBlock,
    ResponseComputerLeftMouseUpToolUseBlock,
    ResponseComputerMiddleClickToolUseBlock,
    ResponseComputerMouseMoveToolUseBlock,
    ResponseComputerRightClickToolUseBlock,
    ResponseComputerScreenshotToolUseBlock,
    ResponseComputerScrollToolUseBlock,
    ResponseComputerTripleClickToolUseBlock,
    ResponseComputerTypeToolUseBlock,
    ResponseComputerWaitToolUseBlock,
    ResponseComputerZoomToolUseBlock,
    AvailableToolsLimitExceededError,
    CompactionBlockAmbiguousError,
    CompactionBlockMisplacedError,
    CompactionContentMismatchError,
    CompactionIncompleteTurnError,
    CompactionNothingToSummarizeError,
    CompactionSignatureInvalidError,
    CompactionTooManyToolReferencesError,
    CompactionToolChangesMismatchError,
    DocumentTextLimitExceededError,
    ImageDimensionsTooLargeError,
    MediaDownloadFailedError,
    MediaProcessingFailedError,
    ThreadAlreadyContinuedError,
    ThreadContinueInFlightError,
    ThreadFingerprintMismatchError,
    ThreadUnsupportedRequestError,
    ToolNameConflictError,
    ToolReferenceUnresolvedError,
    ThreadNotFoundError,
    SchemaCompilationRateLimitExceededError,
    CompactionUnavailableError,
)
```

Methods:

- <code title="post /v1/messages">client.messages.<a href="./src/anthropic/resources/messages/messages.py">create</a>(\*\*<a href="src/anthropic/types/message_create_params.py">params</a>) -> <a href="./src/anthropic/types/message.py">Message</a></code>
- <code>client.messages.<a href="./src/anthropic/resources/messages.py">stream</a>(\*args) -> MessageStreamManager[MessageStream] | MessageStreamManager[MessageStreamT]</code>
- <code title="post /v1/messages/count_tokens">client.messages.<a href="./src/anthropic/resources/messages/messages.py">count_tokens</a>(\*\*<a href="src/anthropic/types/message_count_tokens_params.py">params</a>) -> <a href="./src/anthropic/types/message_tokens_count.py">MessageTokensCount</a></code>

## Batches

Types:

```python
from anthropic.types.messages import (
    DeletedMessageBatch,
    MessageBatch,
    MessageBatchCanceledResult,
    MessageBatchErroredResult,
    MessageBatchExpiredResult,
    MessageBatchIndividualResponse,
    MessageBatchRequestCounts,
    MessageBatchResult,
    MessageBatchSucceededResult,
)
```

Methods:

- <code title="post /v1/messages/batches">client.messages.batches.<a href="./src/anthropic/resources/messages/batches.py">create</a>(\*\*<a href="src/anthropic/types/messages/batch_create_params.py">params</a>) -> <a href="./src/anthropic/types/messages/message_batch.py">MessageBatch</a></code>
- <code title="get /v1/messages/batches/{message_batch_id}">client.messages.batches.<a href="./src/anthropic/resources/messages/batches.py">retrieve</a>(message_batch_id) -> <a href="./src/anthropic/types/messages/message_batch.py">MessageBatch</a></code>
- <code title="get /v1/messages/batches">client.messages.batches.<a href="./src/anthropic/resources/messages/batches.py">list</a>(\*\*<a href="src/anthropic/types/messages/batch_list_params.py">params</a>) -> <a href="./src/anthropic/types/messages/message_batch.py">SyncPage[MessageBatch]</a></code>
- <code title="delete /v1/messages/batches/{message_batch_id}">client.messages.batches.<a href="./src/anthropic/resources/messages/batches.py">delete</a>(message_batch_id) -> <a href="./src/anthropic/types/messages/deleted_message_batch.py">DeletedMessageBatch</a></code>
- <code title="post /v1/messages/batches/{message_batch_id}/cancel">client.messages.batches.<a href="./src/anthropic/resources/messages/batches.py">cancel</a>(message_batch_id) -> <a href="./src/anthropic/types/messages/message_batch.py">MessageBatch</a></code>
- <code title="get /v1/messages/batches/{message_batch_id}/results">client.messages.batches.<a href="./src/anthropic/resources/messages/batches.py">results</a>(message_batch_id) -> <a href="./src/anthropic/types/messages/message_batch_individual_response.py">JSONLDecoder[MessageBatchIndividualResponse]</a></code>

# Models

Types:

```python
from anthropic.types import (
    CapabilitySupport,
    ContextManagementCapability,
    EffortCapability,
    ModelCapabilities,
    ModelInfo,
    ModelLine,
    ServerToolsCapability,
    ThinkingCapability,
    ThinkingTypes,
)
```

Methods:

- <code title="get /v1/models/{model_id}">client.models.<a href="./src/anthropic/resources/models.py">retrieve</a>(model_id) -> <a href="./src/anthropic/types/model_info.py">ModelInfo</a></code>
- <code title="get /v1/models">client.models.<a href="./src/anthropic/resources/models.py">list</a>(\*\*<a href="src/anthropic/types/model_list_params.py">params</a>) -> <a href="./src/anthropic/types/model_info.py">SyncPage[ModelInfo]</a></code>

# Files

Types:

```python
from anthropic.types import (
    DeletedFile,
    FileExpiredErrorDetails,
    FileMetadata,
    FileNotDownloadableErrorDetails,
    StorageQuotaExceededErrorDetails,
    FileNotDownloadableError,
    StorageQuotaExceededError,
    FileExpiredError,
)
```

Methods:

- <code title="get /v1/files">client.files.<a href="./src/anthropic/resources/files.py">list</a>(\*\*<a href="src/anthropic/types/file_list_params.py">params</a>) -> <a href="./src/anthropic/types/file_metadata.py">SyncPageCursor[FileMetadata]</a></code>
- <code title="delete /v1/files/{file_id}">client.files.<a href="./src/anthropic/resources/files.py">delete</a>(file_id) -> <a href="./src/anthropic/types/deleted_file.py">DeletedFile</a></code>
- <code title="get /v1/files/{file_id}/content">client.files.<a href="./src/anthropic/resources/files.py">download</a>(file_id) -> BinaryAPIResponse</code>
- <code title="get /v1/files/{file_id}">client.files.<a href="./src/anthropic/resources/files.py">retrieve_metadata</a>(file_id) -> <a href="./src/anthropic/types/file_metadata.py">FileMetadata</a></code>
- <code title="post /v1/files">client.files.<a href="./src/anthropic/resources/files.py">upload</a>(\*\*<a href="src/anthropic/types/file_upload_params.py">params</a>) -> <a href="./src/anthropic/types/file_metadata.py">FileMetadata</a></code>

# Skills

Types:

```python
from anthropic.types import (
    DeletedSkill,
    Skill,
    SkillReadBlockedUndecryptableErrorDetails,
    SkillSource,
    SkillReadBlockedUndecryptableError,
)
```

Methods:

- <code title="post /v1/skills">client.skills.<a href="./src/anthropic/resources/skills/skills.py">create</a>(\*\*<a href="src/anthropic/types/skill_create_params.py">params</a>) -> <a href="./src/anthropic/types/skill.py">Skill</a></code>
- <code title="get /v1/skills/{skill_id}">client.skills.<a href="./src/anthropic/resources/skills/skills.py">retrieve</a>(skill_id) -> <a href="./src/anthropic/types/skill.py">Skill</a></code>
- <code title="get /v1/skills">client.skills.<a href="./src/anthropic/resources/skills/skills.py">list</a>(\*\*<a href="src/anthropic/types/skill_list_params.py">params</a>) -> <a href="./src/anthropic/types/skill.py">SyncPageCursor[Skill]</a></code>
- <code title="delete /v1/skills/{skill_id}">client.skills.<a href="./src/anthropic/resources/skills/skills.py">delete</a>(skill_id) -> <a href="./src/anthropic/types/deleted_skill.py">DeletedSkill</a></code>

## Versions

Types:

```python
from anthropic.types.skills import DeletedSkillVersion, SkillVersion
```

Methods:

- <code title="post /v1/skills/{skill_id}/versions">client.skills.versions.<a href="./src/anthropic/resources/skills/versions.py">create</a>(skill_id, \*\*<a href="src/anthropic/types/skills/version_create_params.py">params</a>) -> <a href="./src/anthropic/types/skills/skill_version.py">SkillVersion</a></code>
- <code title="get /v1/skills/{skill_id}/versions/{version}">client.skills.versions.<a href="./src/anthropic/resources/skills/versions.py">retrieve</a>(version, \*, skill_id) -> <a href="./src/anthropic/types/skills/skill_version.py">SkillVersion</a></code>
- <code title="get /v1/skills/{skill_id}/versions">client.skills.versions.<a href="./src/anthropic/resources/skills/versions.py">list</a>(skill_id, \*\*<a href="src/anthropic/types/skills/version_list_params.py">params</a>) -> <a href="./src/anthropic/types/skills/skill_version.py">SyncPageCursor[SkillVersion]</a></code>
- <code title="delete /v1/skills/{skill_id}/versions/{version}">client.skills.versions.<a href="./src/anthropic/resources/skills/versions.py">delete</a>(version, \*, skill_id) -> <a href="./src/anthropic/types/skills/deleted_skill_version.py">DeletedSkillVersion</a></code>

# UserProfiles

Types:

```python
from anthropic.types import (
    DeletedUserProfile,
    UserProfile,
    UserProfileAccessType,
    UserProfileBillingNotAuthorizedErrorDetails,
    UserProfileCyberProgram,
    UserProfileCyberRequirements,
    UserProfileCyberTier,
    UserProfileEfsFeature,
    UserProfileEfsProgram,
    UserProfileEnforcementAction,
    UserProfileEnforcementActionBan,
    UserProfileEnforcementActionNextStep,
    UserProfileEnforcementActionReason,
    UserProfileEnforcementActionRestriction,
    UserProfileEnforcementStatus,
    UserProfileExternalUserAccountStatus,
    UserProfileExternalUserDetails,
    UserProfileExternalUserDetailsParams,
    UserProfileExternalUserEntityType,
    UserProfileListOrder,
    UserProfileListOrderBy,
    UserProfileNotBillableErrorDetails,
    UserProfileNotFoundErrorDetails,
    UserProfileProgramStatus,
    UserProfilePrograms,
    UserProfileRequiredErrorDetails,
    UserProfileNotFoundError,
    UserProfileRequiredError,
    UserProfileBillingNotAuthorizedError,
    UserProfileNotBillableError,
)
```

Methods:

- <code title="post /v1/user_profiles">client.user_profiles.<a href="./src/anthropic/resources/user_profiles/user_profiles.py">create</a>(\*\*<a href="src/anthropic/types/user_profile_create_params.py">params</a>) -> <a href="./src/anthropic/types/user_profile.py">UserProfile</a></code>
- <code title="get /v1/user_profiles/{user_profile_id}">client.user_profiles.<a href="./src/anthropic/resources/user_profiles/user_profiles.py">retrieve</a>(user_profile_id) -> <a href="./src/anthropic/types/user_profile.py">UserProfile</a></code>
- <code title="post /v1/user_profiles/{user_profile_id}">client.user_profiles.<a href="./src/anthropic/resources/user_profiles/user_profiles.py">update</a>(user_profile_id, \*\*<a href="src/anthropic/types/user_profile_update_params.py">params</a>) -> <a href="./src/anthropic/types/user_profile.py">UserProfile</a></code>
- <code title="get /v1/user_profiles">client.user_profiles.<a href="./src/anthropic/resources/user_profiles/user_profiles.py">list</a>(\*\*<a href="src/anthropic/types/user_profile_list_params.py">params</a>) -> <a href="./src/anthropic/types/user_profile.py">SyncPageCursor[UserProfile]</a></code>
- <code title="delete /v1/user_profiles/{user_profile_id}">client.user_profiles.<a href="./src/anthropic/resources/user_profiles/user_profiles.py">delete</a>(user_profile_id) -> <a href="./src/anthropic/types/deleted_user_profile.py">DeletedUserProfile</a></code>

## ActionURLs

Types:

```python
from anthropic.types.user_profiles import UserProfileActionURL, UserProfileEnrollEndUserActionParam
```

Methods:

- <code title="post /v1/user_profiles/{user_profile_id}/action_urls">client.user_profiles.action_urls.<a href="./src/anthropic/resources/user_profiles/action_urls.py">create</a>(user_profile_id, \*\*<a href="src/anthropic/types/user_profiles/action_url_create_params.py">params</a>) -> <a href="./src/anthropic/types/user_profiles/user_profile_action_url.py">UserProfileActionURL</a></code>

# Organization

Types:

```python
from anthropic.types import (
    APIKeyRequesterUnconfirmedErrorDetails,
    ChangeOutcomeUnknownErrorDetails,
    ConcurrentMembershipChangeErrorDetails,
    OrgMemberLimitExceededErrorDetails,
    OrganizationInfo,
    OrganizationRole,
    RBACRoleNotFoundErrorDetails,
    OrgMemberLimitExceededError,
    APIKeyRequesterUnconfirmedError,
    RBACRoleNotFoundError,
    ConcurrentMembershipChangeError,
    ChangeOutcomeUnknownError,
)
```

Methods:

- <code title="get /v1/organizations/me">client.organization.<a href="./src/anthropic/resources/organization/organization.py">retrieve</a>() -> <a href="./src/anthropic/types/organization_info.py">OrganizationInfo</a></code>

## APIKeys

Types:

```python
from anthropic.types.organization import (
    APIKey,
    APIKeyCreatedBy,
    APIKeyOrganizationScope,
    APIKeyServiceAccountActor,
    APIKeyType,
    APIKeyUserActor,
    APIKeyWorkspaceScope,
    OrgAPIKeyLimitExceededErrorDetails,
    WorkspaceAPIKeyLimitExceededErrorDetails,
    OrgAPIKeyLimitExceededError,
    WorkspaceAPIKeyLimitExceededError,
)
```

Methods:

- <code title="get /v1/organizations/api_keys/{api_key_id}">client.organization.api_keys.<a href="./src/anthropic/resources/organization/api_keys.py">retrieve</a>(api_key_id) -> <a href="./src/anthropic/types/organization/api_key.py">APIKey</a></code>
- <code title="post /v1/organizations/api_keys/{api_key_id}">client.organization.api_keys.<a href="./src/anthropic/resources/organization/api_keys.py">update</a>(api_key_id, \*\*<a href="src/anthropic/types/organization/api_key_update_params.py">params</a>) -> <a href="./src/anthropic/types/organization/api_key.py">APIKey</a></code>
- <code title="get /v1/organizations/api_keys">client.organization.api_keys.<a href="./src/anthropic/resources/organization/api_keys.py">list</a>(\*\*<a href="src/anthropic/types/organization/api_key_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/api_key.py">SyncPage[APIKey]</a></code>

## ExternalKeys

Types:

```python
from anthropic.types.organization import (
    AWSExternalKeyConfig,
    AWSExternalKeyConfigParam,
    AzureExternalKeyConfig,
    AzureExternalKeyConfigParam,
    ExternalKey,
    ExternalKeyAttachedAttachment,
    ExternalKeyChangedErrorDetails,
    ExternalKeyInWorkspacePolicyErrorDetails,
    ExternalKeyUnattachedAttachment,
    ExternalKeyValidationFailedErrorDetails,
    ExternalKeyValidationTimedOutErrorDetails,
    GCPExternalKeyConfig,
    GCPExternalKeyConfigParam,
    ExternalKeyDeleteResponse,
    ExternalKeyValidateResponse,
    ExternalKeyInWorkspacePolicyError,
    ExternalKeyValidationFailedError,
    ExternalKeyValidationTimedOutError,
    ExternalKeyChangedError,
)
```

Methods:

- <code title="post /v1/organizations/external_keys">client.organization.external_keys.<a href="./src/anthropic/resources/organization/external_keys.py">create</a>(\*\*<a href="src/anthropic/types/organization/external_key_create_params.py">params</a>) -> <a href="./src/anthropic/types/organization/external_key.py">ExternalKey</a></code>
- <code title="get /v1/organizations/external_keys/{external_key_id}">client.organization.external_keys.<a href="./src/anthropic/resources/organization/external_keys.py">retrieve</a>(external_key_id) -> <a href="./src/anthropic/types/organization/external_key.py">ExternalKey</a></code>
- <code title="post /v1/organizations/external_keys/{external_key_id}">client.organization.external_keys.<a href="./src/anthropic/resources/organization/external_keys.py">update</a>(external_key_id, \*\*<a href="src/anthropic/types/organization/external_key_update_params.py">params</a>) -> <a href="./src/anthropic/types/organization/external_key.py">ExternalKey</a></code>
- <code title="get /v1/organizations/external_keys">client.organization.external_keys.<a href="./src/anthropic/resources/organization/external_keys.py">list</a>(\*\*<a href="src/anthropic/types/organization/external_key_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/external_key.py">SyncPageCursor[ExternalKey]</a></code>
- <code title="delete /v1/organizations/external_keys/{external_key_id}">client.organization.external_keys.<a href="./src/anthropic/resources/organization/external_keys.py">delete</a>(external_key_id) -> <a href="./src/anthropic/types/organization/external_key_delete_response.py">ExternalKeyDeleteResponse</a></code>
- <code title="post /v1/organizations/external_keys/{external_key_id}/validate">client.organization.external_keys.<a href="./src/anthropic/resources/organization/external_keys.py">validate</a>(external_key_id) -> <a href="./src/anthropic/types/organization/external_key_validate_response.py">ExternalKeyValidateResponse</a></code>

## Federation

### Issuers

Types:

```python
from anthropic.types.organization.federation import (
    FederationIssuer,
    FederationIssuerPollStatus,
    JWKSDiscovery,
    JWKSDiscoveryParam,
    JWKSExplicitURL,
    JWKSExplicitURLParam,
    JWKSInline,
    JWKSInlineParam,
)
```

Methods:

- <code title="post /v1/organizations/federation_issuers">client.organization.federation.issuers.<a href="./src/anthropic/resources/organization/federation/issuers.py">create</a>(\*\*<a href="src/anthropic/types/organization/federation/issuer_create_params.py">params</a>) -> <a href="./src/anthropic/types/organization/federation/federation_issuer.py">FederationIssuer</a></code>
- <code title="get /v1/organizations/federation_issuers/{federation_issuer_id}">client.organization.federation.issuers.<a href="./src/anthropic/resources/organization/federation/issuers.py">retrieve</a>(federation_issuer_id) -> <a href="./src/anthropic/types/organization/federation/federation_issuer.py">FederationIssuer</a></code>
- <code title="post /v1/organizations/federation_issuers/{federation_issuer_id}">client.organization.federation.issuers.<a href="./src/anthropic/resources/organization/federation/issuers.py">update</a>(federation_issuer_id, \*\*<a href="src/anthropic/types/organization/federation/issuer_update_params.py">params</a>) -> <a href="./src/anthropic/types/organization/federation/federation_issuer.py">FederationIssuer</a></code>
- <code title="get /v1/organizations/federation_issuers">client.organization.federation.issuers.<a href="./src/anthropic/resources/organization/federation/issuers.py">list</a>(\*\*<a href="src/anthropic/types/organization/federation/issuer_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/federation/federation_issuer.py">SyncPageCursor[FederationIssuer]</a></code>
- <code title="post /v1/organizations/federation_issuers/{federation_issuer_id}/archive">client.organization.federation.issuers.<a href="./src/anthropic/resources/organization/federation/issuers.py">archive</a>(federation_issuer_id) -> <a href="./src/anthropic/types/organization/federation/federation_issuer.py">FederationIssuer</a></code>

### Rules

Types:

```python
from anthropic.types.organization.federation import (
    FederationRule,
    FederationRuleMatch,
    FederationRuleMatchParam,
    FederationRuleWorkspace,
    ServiceAccountTarget,
    ServiceAccountTargetParam,
)
```

Methods:

- <code title="post /v1/organizations/federation_rules">client.organization.federation.rules.<a href="./src/anthropic/resources/organization/federation/rules/rules.py">create</a>(\*\*<a href="src/anthropic/types/organization/federation/rule_create_params.py">params</a>) -> <a href="./src/anthropic/types/organization/federation/federation_rule.py">FederationRule</a></code>
- <code title="get /v1/organizations/federation_rules/{federation_rule_id}">client.organization.federation.rules.<a href="./src/anthropic/resources/organization/federation/rules/rules.py">retrieve</a>(federation_rule_id) -> <a href="./src/anthropic/types/organization/federation/federation_rule.py">FederationRule</a></code>
- <code title="post /v1/organizations/federation_rules/{federation_rule_id}">client.organization.federation.rules.<a href="./src/anthropic/resources/organization/federation/rules/rules.py">update</a>(federation_rule_id, \*\*<a href="src/anthropic/types/organization/federation/rule_update_params.py">params</a>) -> <a href="./src/anthropic/types/organization/federation/federation_rule.py">FederationRule</a></code>
- <code title="get /v1/organizations/federation_rules">client.organization.federation.rules.<a href="./src/anthropic/resources/organization/federation/rules/rules.py">list</a>(\*\*<a href="src/anthropic/types/organization/federation/rule_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/federation/federation_rule.py">SyncPageCursor[FederationRule]</a></code>
- <code title="post /v1/organizations/federation_rules/{federation_rule_id}/archive">client.organization.federation.rules.<a href="./src/anthropic/resources/organization/federation/rules/rules.py">archive</a>(federation_rule_id) -> <a href="./src/anthropic/types/organization/federation/federation_rule.py">FederationRule</a></code>

#### Workspaces

Types:

```python
from anthropic.types.organization.federation.rules import WorkspaceRemoveResponse
```

Methods:

- <code title="get /v1/organizations/federation_rules/{federation_rule_id}/workspaces">client.organization.federation.rules.workspaces.<a href="./src/anthropic/resources/organization/federation/rules/workspaces.py">list</a>(federation_rule_id, \*\*<a href="src/anthropic/types/organization/federation/rules/workspace_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/federation/federation_rule_workspace.py">SyncPageCursor[FederationRuleWorkspace]</a></code>
- <code title="post /v1/organizations/federation_rules/{federation_rule_id}/workspaces">client.organization.federation.rules.workspaces.<a href="./src/anthropic/resources/organization/federation/rules/workspaces.py">add</a>(federation_rule_id, \*\*<a href="src/anthropic/types/organization/federation/rules/workspace_add_params.py">params</a>) -> <a href="./src/anthropic/types/organization/federation/federation_rule_workspace.py">FederationRuleWorkspace</a></code>
- <code title="delete /v1/organizations/federation_rules/{federation_rule_id}/workspaces/{workspace_id}">client.organization.federation.rules.workspaces.<a href="./src/anthropic/resources/organization/federation/rules/workspaces.py">remove</a>(workspace_id, \*, federation_rule_id) -> <a href="./src/anthropic/types/organization/federation/rules/workspace_remove_response.py">WorkspaceRemoveResponse</a></code>

## Invites

Types:

```python
from anthropic.types.organization import (
    AlreadyMemberErrorDetails,
    CannotInviteEmailsWithUnverifiedDomainsErrorDetails,
    EmailDomainNotAllowedErrorDetails,
    InviteAlreadyExistsErrorDetails,
    OrganizationInvite,
    InviteDeleteResponse,
    AlreadyMemberError,
    CannotInviteEmailsWithUnverifiedDomainsError,
    EmailDomainNotAllowedError,
    InviteAlreadyExistsError,
)
```

Methods:

- <code title="post /v1/organizations/invites">client.organization.invites.<a href="./src/anthropic/resources/organization/invites.py">create</a>(\*\*<a href="src/anthropic/types/organization/invite_create_params.py">params</a>) -> <a href="./src/anthropic/types/organization/organization_invite.py">OrganizationInvite</a></code>
- <code title="get /v1/organizations/invites/{invite_id}">client.organization.invites.<a href="./src/anthropic/resources/organization/invites.py">retrieve</a>(invite_id) -> <a href="./src/anthropic/types/organization/organization_invite.py">OrganizationInvite</a></code>
- <code title="get /v1/organizations/invites">client.organization.invites.<a href="./src/anthropic/resources/organization/invites.py">list</a>(\*\*<a href="src/anthropic/types/organization/invite_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/organization_invite.py">SyncPage[OrganizationInvite]</a></code>
- <code title="delete /v1/organizations/invites/{invite_id}">client.organization.invites.<a href="./src/anthropic/resources/organization/invites.py">delete</a>(invite_id) -> <a href="./src/anthropic/types/organization/invite_delete_response.py">InviteDeleteResponse</a></code>

## ServiceAccounts

Types:

```python
from anthropic.types.organization import ServiceAccount, ServiceAccountWorkspaceMember
```

Methods:

- <code title="post /v1/organizations/service_accounts">client.organization.service_accounts.<a href="./src/anthropic/resources/organization/service_accounts/service_accounts.py">create</a>(\*\*<a href="src/anthropic/types/organization/service_account_create_params.py">params</a>) -> <a href="./src/anthropic/types/organization/service_account.py">ServiceAccount</a></code>
- <code title="get /v1/organizations/service_accounts/{service_account_id}">client.organization.service_accounts.<a href="./src/anthropic/resources/organization/service_accounts/service_accounts.py">retrieve</a>(service_account_id) -> <a href="./src/anthropic/types/organization/service_account.py">ServiceAccount</a></code>
- <code title="post /v1/organizations/service_accounts/{service_account_id}">client.organization.service_accounts.<a href="./src/anthropic/resources/organization/service_accounts/service_accounts.py">update</a>(service_account_id, \*\*<a href="src/anthropic/types/organization/service_account_update_params.py">params</a>) -> <a href="./src/anthropic/types/organization/service_account.py">ServiceAccount</a></code>
- <code title="get /v1/organizations/service_accounts">client.organization.service_accounts.<a href="./src/anthropic/resources/organization/service_accounts/service_accounts.py">list</a>(\*\*<a href="src/anthropic/types/organization/service_account_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/service_account.py">SyncPageCursor[ServiceAccount]</a></code>
- <code title="post /v1/organizations/service_accounts/{service_account_id}/archive">client.organization.service_accounts.<a href="./src/anthropic/resources/organization/service_accounts/service_accounts.py">archive</a>(service_account_id) -> <a href="./src/anthropic/types/organization/service_account.py">ServiceAccount</a></code>

### Workspaces

Types:

```python
from anthropic.types.organization.service_accounts import WorkspaceRemoveResponse
```

Methods:

- <code title="get /v1/organizations/service_accounts/{service_account_id}/workspaces">client.organization.service_accounts.workspaces.<a href="./src/anthropic/resources/organization/service_accounts/workspaces.py">list</a>(service_account_id, \*\*<a href="src/anthropic/types/organization/service_accounts/workspace_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/service_account_workspace_member.py">SyncPageCursor[ServiceAccountWorkspaceMember]</a></code>
- <code title="post /v1/organizations/service_accounts/{service_account_id}/workspaces">client.organization.service_accounts.workspaces.<a href="./src/anthropic/resources/organization/service_accounts/workspaces.py">add</a>(service_account_id, \*\*<a href="src/anthropic/types/organization/service_accounts/workspace_add_params.py">params</a>) -> <a href="./src/anthropic/types/organization/service_account_workspace_member.py">ServiceAccountWorkspaceMember</a></code>
- <code title="delete /v1/organizations/service_accounts/{service_account_id}/workspaces/{workspace_id}">client.organization.service_accounts.workspaces.<a href="./src/anthropic/resources/organization/service_accounts/workspaces.py">remove</a>(workspace_id, \*, service_account_id) -> <a href="./src/anthropic/types/organization/service_accounts/workspace_remove_response.py">WorkspaceRemoveResponse</a></code>

## Users

Types:

```python
from anthropic.types.organization import (
    CannotRemoveLastMemberErrorDetails,
    OrganizationUser,
    UserRemoveResponse,
    CannotRemoveLastMemberError,
)
```

Methods:

- <code title="get /v1/organizations/users/{user_id}">client.organization.users.<a href="./src/anthropic/resources/organization/users.py">retrieve</a>(user_id) -> <a href="./src/anthropic/types/organization/organization_user.py">OrganizationUser</a></code>
- <code title="post /v1/organizations/users/{user_id}">client.organization.users.<a href="./src/anthropic/resources/organization/users.py">update</a>(user_id, \*\*<a href="src/anthropic/types/organization/user_update_params.py">params</a>) -> <a href="./src/anthropic/types/organization/organization_user.py">OrganizationUser</a></code>
- <code title="get /v1/organizations/users">client.organization.users.<a href="./src/anthropic/resources/organization/users.py">list</a>(\*\*<a href="src/anthropic/types/organization/user_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/organization_user.py">SyncPage[OrganizationUser]</a></code>
- <code title="delete /v1/organizations/users/{user_id}">client.organization.users.<a href="./src/anthropic/resources/organization/users.py">remove</a>(user_id) -> <a href="./src/anthropic/types/organization/user_remove_response.py">UserRemoveResponse</a></code>

## Workspaces

Types:

```python
from anthropic.types.organization import (
    AllowedInferenceGeo,
    BAAConfirmationRequiredErrorDetails,
    DataResidency,
    DataResidencyCreateConfigParam,
    DataResidencyUpdateConfigParam,
    KeyProfileMismatchErrorDetails,
    NoBillingWorkspaceRole,
    StorageAttachedDuringArchiveErrorDetails,
    StorageProfileMismatchErrorDetails,
    UserProfileClearedErrorDetails,
    Workspace,
    WorkspaceCreatedIncompleteErrorDetails,
    WorkspaceMember,
    WorkspaceMemberLimitExceededErrorDetails,
    WorkspacePolicyField,
    WorkspacePolicyViolationErrorDetails,
    WorkspaceRole,
    BAAConfirmationRequiredError,
    KeyProfileMismatchError,
    StorageProfileMismatchError,
    UserProfileClearedError,
    WorkspaceMemberLimitExceededError,
    WorkspacePolicyViolationError,
    StorageAttachedDuringArchiveError,
    WorkspaceCreatedIncompleteError,
)
```

Methods:

- <code title="post /v1/organizations/workspaces">client.organization.workspaces.<a href="./src/anthropic/resources/organization/workspaces/workspaces.py">create</a>(\*\*<a href="src/anthropic/types/organization/workspace_create_params.py">params</a>) -> <a href="./src/anthropic/types/organization/workspace.py">Workspace</a></code>
- <code title="get /v1/organizations/workspaces/{workspace_id}">client.organization.workspaces.<a href="./src/anthropic/resources/organization/workspaces/workspaces.py">retrieve</a>(workspace_id) -> <a href="./src/anthropic/types/organization/workspace.py">Workspace</a></code>
- <code title="post /v1/organizations/workspaces/{workspace_id}">client.organization.workspaces.<a href="./src/anthropic/resources/organization/workspaces/workspaces.py">update</a>(workspace_id, \*\*<a href="src/anthropic/types/organization/workspace_update_params.py">params</a>) -> <a href="./src/anthropic/types/organization/workspace.py">Workspace</a></code>
- <code title="get /v1/organizations/workspaces">client.organization.workspaces.<a href="./src/anthropic/resources/organization/workspaces/workspaces.py">list</a>(\*\*<a href="src/anthropic/types/organization/workspace_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/workspace.py">SyncPage[Workspace]</a></code>
- <code title="post /v1/organizations/workspaces/{workspace_id}/archive">client.organization.workspaces.<a href="./src/anthropic/resources/organization/workspaces/workspaces.py">archive</a>(workspace_id) -> <a href="./src/anthropic/types/organization/workspace.py">Workspace</a></code>

### RateLimits

Types:

```python
from anthropic.types.organization.workspaces import (
    WorkspaceRateLimit,
    WorkspaceRateLimitOrganizationSource,
    WorkspaceRateLimitType,
    WorkspaceRateLimitUpdateValueParam,
    WorkspaceRateLimitValue,
    WorkspaceRateLimitWorkspaceSource,
)
```

Methods:

- <code title="post /v1/organizations/workspaces/{workspace_id}/rate_limits/{rate_limit_id}">client.organization.workspaces.rate_limits.<a href="./src/anthropic/resources/organization/workspaces/rate_limits.py">update</a>(rate_limit_id, \*, workspace_id, \*\*<a href="src/anthropic/types/organization/workspaces/rate_limit_update_params.py">params</a>) -> <a href="./src/anthropic/types/organization/workspaces/workspace_rate_limit.py">WorkspaceRateLimit</a></code>
- <code title="get /v1/organizations/workspaces/{workspace_id}/rate_limits">client.organization.workspaces.rate_limits.<a href="./src/anthropic/resources/organization/workspaces/rate_limits.py">list</a>(workspace_id, \*\*<a href="src/anthropic/types/organization/workspaces/rate_limit_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/workspaces/workspace_rate_limit.py">SyncPageCursor[WorkspaceRateLimit]</a></code>

### Members

Types:

```python
from anthropic.types.organization.workspaces import MemberRemoveResponse
```

Methods:

- <code title="get /v1/organizations/workspaces/{workspace_id}/members/{user_id}">client.organization.workspaces.members.<a href="./src/anthropic/resources/organization/workspaces/members.py">retrieve</a>(user_id, \*, workspace_id) -> <a href="./src/anthropic/types/organization/workspace_member.py">WorkspaceMember</a></code>
- <code title="post /v1/organizations/workspaces/{workspace_id}/members/{user_id}">client.organization.workspaces.members.<a href="./src/anthropic/resources/organization/workspaces/members.py">update</a>(user_id, \*, workspace_id, \*\*<a href="src/anthropic/types/organization/workspaces/member_update_params.py">params</a>) -> <a href="./src/anthropic/types/organization/workspace_member.py">WorkspaceMember</a></code>
- <code title="get /v1/organizations/workspaces/{workspace_id}/members">client.organization.workspaces.members.<a href="./src/anthropic/resources/organization/workspaces/members.py">list</a>(workspace_id, \*\*<a href="src/anthropic/types/organization/workspaces/member_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/workspace_member.py">SyncPage[WorkspaceMember]</a></code>
- <code title="post /v1/organizations/workspaces/{workspace_id}/members">client.organization.workspaces.members.<a href="./src/anthropic/resources/organization/workspaces/members.py">add</a>(workspace_id, \*\*<a href="src/anthropic/types/organization/workspaces/member_add_params.py">params</a>) -> <a href="./src/anthropic/types/organization/workspace_member.py">WorkspaceMember</a></code>
- <code title="delete /v1/organizations/workspaces/{workspace_id}/members/{user_id}">client.organization.workspaces.members.<a href="./src/anthropic/resources/organization/workspaces/members.py">remove</a>(user_id, \*, workspace_id) -> <a href="./src/anthropic/types/organization/workspaces/member_remove_response.py">MemberRemoveResponse</a></code>

### ServiceAccounts

Types:

```python
from anthropic.types.organization.workspaces import ServiceAccountRemoveResponse
```

Methods:

- <code title="get /v1/organizations/workspaces/{workspace_id}/service_accounts/{service_account_id}">client.organization.workspaces.service_accounts.<a href="./src/anthropic/resources/organization/workspaces/service_accounts.py">retrieve</a>(service_account_id, \*, workspace_id) -> <a href="./src/anthropic/types/organization/service_account_workspace_member.py">ServiceAccountWorkspaceMember</a></code>
- <code title="post /v1/organizations/workspaces/{workspace_id}/service_accounts/{service_account_id}">client.organization.workspaces.service_accounts.<a href="./src/anthropic/resources/organization/workspaces/service_accounts.py">update</a>(service_account_id, \*, workspace_id, \*\*<a href="src/anthropic/types/organization/workspaces/service_account_update_params.py">params</a>) -> <a href="./src/anthropic/types/organization/service_account_workspace_member.py">ServiceAccountWorkspaceMember</a></code>
- <code title="get /v1/organizations/workspaces/{workspace_id}/service_accounts">client.organization.workspaces.service_accounts.<a href="./src/anthropic/resources/organization/workspaces/service_accounts.py">list</a>(workspace_id, \*\*<a href="src/anthropic/types/organization/workspaces/service_account_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/service_account_workspace_member.py">SyncPageCursor[ServiceAccountWorkspaceMember]</a></code>
- <code title="post /v1/organizations/workspaces/{workspace_id}/service_accounts">client.organization.workspaces.service_accounts.<a href="./src/anthropic/resources/organization/workspaces/service_accounts.py">add</a>(workspace_id, \*\*<a href="src/anthropic/types/organization/workspaces/service_account_add_params.py">params</a>) -> <a href="./src/anthropic/types/organization/service_account_workspace_member.py">ServiceAccountWorkspaceMember</a></code>
- <code title="delete /v1/organizations/workspaces/{workspace_id}/service_accounts/{service_account_id}">client.organization.workspaces.service_accounts.<a href="./src/anthropic/resources/organization/workspaces/service_accounts.py">remove</a>(service_account_id, \*, workspace_id) -> <a href="./src/anthropic/types/organization/workspaces/service_account_remove_response.py">ServiceAccountRemoveResponse</a></code>

## RateLimits

Types:

```python
from anthropic.types.organization import (
    OrganizationRateLimit,
    OrganizationRateLimitBatchGroup,
    OrganizationRateLimitFilesGroup,
    OrganizationRateLimitModelGroup,
    OrganizationRateLimitSkillsGroup,
    OrganizationRateLimitTokenCountGroup,
    OrganizationRateLimitValue,
    OrganizationRateLimitWebSearchGroup,
)
```

Methods:

- <code title="get /v1/organizations/rate_limits">client.organization.rate_limits.<a href="./src/anthropic/resources/organization/rate_limits.py">list</a>(\*\*<a href="src/anthropic/types/organization/rate_limit_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/organization_rate_limit.py">SyncPageCursor[OrganizationRateLimit]</a></code>

## ComplianceSettings

Types:

```python
from anthropic.types.organization import (
    ComplianceAPIInUseErrorDetails,
    ComplianceSettingsState,
    ComplianceSettingsStateDisabled,
    ComplianceSettingsStateDisabledParam,
    ComplianceSettingsStateEnabled,
    ComplianceSettingsStateEnabledParam,
    ComplianceSettingsStateParam,
    OrganizationComplianceSettings,
    ComplianceAPIInUseError,
)
```

Methods:

- <code title="get /v1/organizations/compliance_settings">client.organization.compliance_settings.<a href="./src/anthropic/resources/organization/compliance_settings.py">retrieve</a>() -> <a href="./src/anthropic/types/organization/organization_compliance_settings.py">OrganizationComplianceSettings</a></code>
- <code title="post /v1/organizations/compliance_settings">client.organization.compliance_settings.<a href="./src/anthropic/resources/organization/compliance_settings.py">update</a>(\*\*<a href="src/anthropic/types/organization/compliance_setting_update_params.py">params</a>) -> <a href="./src/anthropic/types/organization/organization_compliance_settings.py">OrganizationComplianceSettings</a></code>

## Analytics

Types:

```python
from anthropic.types.organization import (
    AnalyticsArtifactActivity,
    AnalyticsArtifactGroupBy,
    AnalyticsChatCoworkUnifiedChatMetrics,
    AnalyticsChatCoworkUnifiedMetrics,
    AnalyticsChatCoworkUnifiedSessionsMetrics,
    AnalyticsChatMetrics,
    AnalyticsClaudeCodeMetrics,
    AnalyticsClaudeTagMetrics,
    AnalyticsConnectorActivity,
    AnalyticsConnectorChatCoworkUnifiedChatMetrics,
    AnalyticsConnectorChatCoworkUnifiedMetrics,
    AnalyticsConnectorChatCoworkUnifiedSessionsMetrics,
    AnalyticsConnectorChatMetrics,
    AnalyticsConnectorClaudeCodeMetrics,
    AnalyticsConnectorCoworkMetrics,
    AnalyticsConnectorGroupBy,
    AnalyticsConnectorOfficeMetrics,
    AnalyticsConnectorOfficeProductMetrics,
    AnalyticsCoreCodeMetrics,
    AnalyticsCoworkMetrics,
    AnalyticsDesignMetrics,
    AnalyticsLinesOfCode,
    AnalyticsOfficeMetrics,
    AnalyticsOfficeProductMetrics,
    AnalyticsOrder,
    AnalyticsPluginActivity,
    AnalyticsPluginChatCoworkUnifiedMetrics,
    AnalyticsPluginClaudeCodeMetrics,
    AnalyticsPluginCoworkMetrics,
    AnalyticsPluginGroupBy,
    AnalyticsProjectActivity,
    AnalyticsProjectGroupBy,
    AnalyticsScienceMetrics,
    AnalyticsSingleDayActivitySummary,
    AnalyticsSkillActivity,
    AnalyticsSkillChatCoworkUnifiedChatMetrics,
    AnalyticsSkillChatCoworkUnifiedMetrics,
    AnalyticsSkillChatCoworkUnifiedSessionsMetrics,
    AnalyticsSkillChatMetrics,
    AnalyticsSkillClaudeCodeMetrics,
    AnalyticsSkillCoworkMetrics,
    AnalyticsSkillGroupBy,
    AnalyticsSkillOfficeMetrics,
    AnalyticsSkillOfficeProductMetrics,
    AnalyticsToolActionCounts,
    AnalyticsToolActions,
    AnalyticsUser,
    AnalyticsUserActivity,
    AnalyticsUserGroupBy,
)
```

### Summaries

Methods:

- <code title="get /v1/organizations/analytics/summaries">client.organization.analytics.summaries.<a href="./src/anthropic/resources/organization/analytics/summaries.py">list</a>(\*\*<a href="src/anthropic/types/organization/analytics/summary_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/analytics_single_day_activity_summary.py">SyncPageCursor[AnalyticsSingleDayActivitySummary]</a></code>

### Users

Methods:

- <code title="get /v1/organizations/analytics/users">client.organization.analytics.users.<a href="./src/anthropic/resources/organization/analytics/users.py">list</a>(\*\*<a href="src/anthropic/types/organization/analytics/user_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/analytics_user_activity.py">SyncPageCursor[AnalyticsUserActivity]</a></code>

### Apps

#### Chat

##### Projects

Methods:

- <code title="get /v1/organizations/analytics/apps/chat/projects">client.organization.analytics.apps.chat.projects.<a href="./src/anthropic/resources/organization/analytics/apps/chat/projects.py">list</a>(\*\*<a href="src/anthropic/types/organization/analytics/apps/chat/project_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/analytics_project_activity.py">SyncPageCursor[AnalyticsProjectActivity]</a></code>

### Connectors

Methods:

- <code title="get /v1/organizations/analytics/connectors">client.organization.analytics.connectors.<a href="./src/anthropic/resources/organization/analytics/connectors.py">list</a>(\*\*<a href="src/anthropic/types/organization/analytics/connector_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/analytics_connector_activity.py">SyncPageCursor[AnalyticsConnectorActivity]</a></code>

### Plugins

Methods:

- <code title="get /v1/organizations/analytics/plugins">client.organization.analytics.plugins.<a href="./src/anthropic/resources/organization/analytics/plugins.py">list</a>(\*\*<a href="src/anthropic/types/organization/analytics/plugin_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/analytics_plugin_activity.py">SyncPageCursor[AnalyticsPluginActivity]</a></code>

### Skills

Methods:

- <code title="get /v1/organizations/analytics/skills">client.organization.analytics.skills.<a href="./src/anthropic/resources/organization/analytics/skills.py">list</a>(\*\*<a href="src/anthropic/types/organization/analytics/skill_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/analytics_skill_activity.py">SyncPageCursor[AnalyticsSkillActivity]</a></code>

### Artifacts

Methods:

- <code title="get /v1/organizations/analytics/artifacts">client.organization.analytics.artifacts.<a href="./src/anthropic/resources/organization/analytics/artifacts.py">list</a>(\*\*<a href="src/anthropic/types/organization/analytics/artifact_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/analytics_artifact_activity.py">SyncPageCursor[AnalyticsArtifactActivity]</a></code>

## SpendLimits

Types:

```python
from anthropic.types.organization import (
    SpendLimit,
    SpendLimitAutoRaise,
    SpendLimitAutoRaiseRevertsTo,
    SpendLimitAutoRaiseRevertsToAmount,
    SpendLimitAutoRaiseRevertsToInherited,
    SpendLimitOrganizationScope,
    SpendLimitOrganizationServiceScope,
    SpendLimitPeriod,
    SpendLimitRBACGroupScope,
    SpendLimitScopedAPIKeyActor,
    SpendLimitSeatTierScope,
    SpendLimitUsageTierScope,
    SpendLimitUserActor,
    SpendLimitUserScope,
    SpendLimitWorkspaceScope,
    SpendSummary,
)
```

### Effective

Methods:

- <code title="get /v1/organizations/spend_limits/effective">client.organization.spend_limits.effective.<a href="./src/anthropic/resources/organization/spend_limits/effective.py">list</a>(\*\*<a href="src/anthropic/types/organization/spend_limits/effective_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/spend_summary.py">SyncPageCursor[SpendSummary]</a></code>

### IncreaseRequests

Types:

```python
from anthropic.types.organization.spend_limits import (
    SpendLimitIncreaseRequest,
    SpendLimitIncreaseRequestActor,
    SpendLimitIncreaseRequestAutoApprovalResolution,
    SpendLimitIncreaseRequestDecisionResolution,
    SpendLimitIncreaseRequestResolution,
    SpendLimitIncreaseRequestResolvedBy,
    SpendLimitIncreaseRequestStatus,
    IncreaseRequestApproveResponse,
)
```

Methods:

- <code title="get /v1/organizations/spend_limit_increase_requests/{spend_limit_increase_request_id}">client.organization.spend_limits.increase_requests.<a href="./src/anthropic/resources/organization/spend_limits/increase_requests.py">retrieve</a>(spend_limit_increase_request_id) -> <a href="./src/anthropic/types/organization/spend_limits/spend_limit_increase_request.py">SpendLimitIncreaseRequest</a></code>
- <code title="get /v1/organizations/spend_limit_increase_requests">client.organization.spend_limits.increase_requests.<a href="./src/anthropic/resources/organization/spend_limits/increase_requests.py">list</a>(\*\*<a href="src/anthropic/types/organization/spend_limits/increase_request_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/spend_limits/spend_limit_increase_request.py">SyncPageCursor[SpendLimitIncreaseRequest]</a></code>
- <code title="post /v1/organizations/spend_limit_increase_requests/{spend_limit_increase_request_id}/approve">client.organization.spend_limits.increase_requests.<a href="./src/anthropic/resources/organization/spend_limits/increase_requests.py">approve</a>(spend_limit_increase_request_id, \*\*<a href="src/anthropic/types/organization/spend_limits/increase_request_approve_params.py">params</a>) -> <a href="./src/anthropic/types/organization/spend_limits/increase_request_approve_response.py">IncreaseRequestApproveResponse</a></code>
- <code title="post /v1/organizations/spend_limit_increase_requests/{spend_limit_increase_request_id}/deny">client.organization.spend_limits.increase_requests.<a href="./src/anthropic/resources/organization/spend_limits/increase_requests.py">deny</a>(spend_limit_increase_request_id, \*\*<a href="src/anthropic/types/organization/spend_limits/increase_request_deny_params.py">params</a>) -> <a href="./src/anthropic/types/organization/spend_limits/spend_limit_increase_request.py">SpendLimitIncreaseRequest</a></code>

## RBACGroups

Types:

```python
from anthropic.types.organization import (
    DeletedRBACGroup,
    RBACGroup,
    RBACGroupGrantsOwnerAccessErrorDetails,
    RBACGroupOwnerAccessUnconfirmedErrorDetails,
    RBACGroupGrantsOwnerAccessError,
    RBACGroupOwnerAccessUnconfirmedError,
)
```

Methods:

- <code title="post /v1/organizations/rbac_groups">client.organization.rbac_groups.<a href="./src/anthropic/resources/organization/rbac_groups/rbac_groups.py">create</a>(\*\*<a href="src/anthropic/types/organization/rbac_group_create_params.py">params</a>) -> <a href="./src/anthropic/types/organization/rbac_group.py">RBACGroup</a></code>
- <code title="get /v1/organizations/rbac_groups/{rbac_group_id}">client.organization.rbac_groups.<a href="./src/anthropic/resources/organization/rbac_groups/rbac_groups.py">retrieve</a>(rbac_group_id) -> <a href="./src/anthropic/types/organization/rbac_group.py">RBACGroup</a></code>
- <code title="post /v1/organizations/rbac_groups/{rbac_group_id}">client.organization.rbac_groups.<a href="./src/anthropic/resources/organization/rbac_groups/rbac_groups.py">update</a>(rbac_group_id, \*\*<a href="src/anthropic/types/organization/rbac_group_update_params.py">params</a>) -> <a href="./src/anthropic/types/organization/rbac_group.py">RBACGroup</a></code>
- <code title="get /v1/organizations/rbac_groups">client.organization.rbac_groups.<a href="./src/anthropic/resources/organization/rbac_groups/rbac_groups.py">list</a>(\*\*<a href="src/anthropic/types/organization/rbac_group_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/rbac_group.py">SyncPageCursor[RBACGroup]</a></code>
- <code title="delete /v1/organizations/rbac_groups/{rbac_group_id}">client.organization.rbac_groups.<a href="./src/anthropic/resources/organization/rbac_groups/rbac_groups.py">delete</a>(rbac_group_id) -> <a href="./src/anthropic/types/organization/deleted_rbac_group.py">DeletedRBACGroup</a></code>

### Members

Types:

```python
from anthropic.types.organization.rbac_groups import DeletedRBACGroupMember, RBACGroupMember
```

Methods:

- <code title="get /v1/organizations/rbac_groups/{rbac_group_id}/members">client.organization.rbac_groups.members.<a href="./src/anthropic/resources/organization/rbac_groups/members.py">list</a>(rbac_group_id, \*\*<a href="src/anthropic/types/organization/rbac_groups/member_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/rbac_groups/rbac_group_member.py">SyncPageCursor[RBACGroupMember]</a></code>
- <code title="post /v1/organizations/rbac_groups/{rbac_group_id}/members">client.organization.rbac_groups.members.<a href="./src/anthropic/resources/organization/rbac_groups/members.py">add</a>(rbac_group_id, \*\*<a href="src/anthropic/types/organization/rbac_groups/member_add_params.py">params</a>) -> <a href="./src/anthropic/types/organization/rbac_groups/rbac_group_member.py">RBACGroupMember</a></code>
- <code title="delete /v1/organizations/rbac_groups/{rbac_group_id}/members/{user_id}">client.organization.rbac_groups.members.<a href="./src/anthropic/resources/organization/rbac_groups/members.py">remove</a>(user_id, \*, rbac_group_id) -> <a href="./src/anthropic/types/organization/rbac_groups/deleted_rbac_group_member.py">DeletedRBACGroupMember</a></code>

## RBACRoles

Types:

```python
from anthropic.types.organization import (
    RBACRole,
    RBACRoleSource,
    RBACRoleSourceBuiltIn,
    RBACRoleSourceCustom,
)
```

Methods:

- <code title="get /v1/organizations/rbac_roles/{rbac_role_id}">client.organization.rbac_roles.<a href="./src/anthropic/resources/organization/rbac_roles/rbac_roles.py">retrieve</a>(rbac_role_id) -> <a href="./src/anthropic/types/organization/rbac_role.py">RBACRole</a></code>
- <code title="get /v1/organizations/rbac_roles">client.organization.rbac_roles.<a href="./src/anthropic/resources/organization/rbac_roles/rbac_roles.py">list</a>(\*\*<a href="src/anthropic/types/organization/rbac_role_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/rbac_role.py">SyncPageCursor[RBACRole]</a></code>

### Permissions

Types:

```python
from anthropic.types.organization.rbac_roles import (
    RBACAllConnectorsPermissionResource,
    RBACConnectorPermissionResource,
    RBACConnectorScopePermissionResource,
    RBACConnectorToolPermissionResource,
    RBACOrganizationPermissionResource,
    RBACRolePermission,
)
```

Methods:

- <code title="get /v1/organizations/rbac_roles/{rbac_role_id}/permissions">client.organization.rbac_roles.permissions.<a href="./src/anthropic/resources/organization/rbac_roles/permissions.py">list</a>(rbac_role_id, \*\*<a href="src/anthropic/types/organization/rbac_roles/permission_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/rbac_roles/rbac_role_permission.py">SyncPageCursor[RBACRolePermission]</a></code>

## Plugins

Types:

```python
from anthropic.types.organization import (
    DeletedPlugin,
    Plugin,
    PluginActor,
    PluginAPIActor,
    PluginComponent,
    PluginContentScan,
    PluginInstallationPreference,
    PluginInstallationTarget,
    PluginNameTakenErrorDetails,
    PluginOwner,
    PluginOwnerOrganization,
    PluginOwnerType,
    PluginOwnerUser,
    PluginReach,
    PluginShareTarget,
    PluginTargetOrganization,
    PluginTargetOrganizationMember,
    PluginTargetRBACGroup,
    PluginUserActor,
    RegistrationPendingErrorDetails,
    ScanFailedErrorDetails,
    ScanPendingErrorDetails,
    ScanFailedError,
    PluginNameTakenError,
    ScanPendingError,
    RegistrationPendingError,
)
```

Methods:

- <code title="post /v1/organizations/plugins">client.organization.plugins.<a href="./src/anthropic/resources/organization/plugins/plugins.py">create</a>(\*\*<a href="src/anthropic/types/organization/plugin_create_params.py">params</a>) -> <a href="./src/anthropic/types/organization/plugin.py">Plugin</a></code>
- <code title="get /v1/organizations/plugins/{plugin_id}">client.organization.plugins.<a href="./src/anthropic/resources/organization/plugins/plugins.py">retrieve</a>(plugin_id, \*\*<a href="src/anthropic/types/organization/plugin_retrieve_params.py">params</a>) -> <a href="./src/anthropic/types/organization/plugin.py">Plugin</a></code>
- <code title="post /v1/organizations/plugins/{plugin_id}">client.organization.plugins.<a href="./src/anthropic/resources/organization/plugins/plugins.py">update</a>(plugin_id, \*\*<a href="src/anthropic/types/organization/plugin_update_params.py">params</a>) -> <a href="./src/anthropic/types/organization/plugin.py">Plugin</a></code>
- <code title="get /v1/organizations/plugins">client.organization.plugins.<a href="./src/anthropic/resources/organization/plugins/plugins.py">list</a>(\*\*<a href="src/anthropic/types/organization/plugin_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/plugin.py">SyncPageCursor[Plugin]</a></code>
- <code title="delete /v1/organizations/plugins/{plugin_id}">client.organization.plugins.<a href="./src/anthropic/resources/organization/plugins/plugins.py">delete</a>(plugin_id) -> <a href="./src/anthropic/types/organization/deleted_plugin.py">DeletedPlugin</a></code>

### Versions

Types:

```python
from anthropic.types.organization.plugins import PluginVersion
```

Methods:

- <code title="post /v1/organizations/plugins/{plugin_id}/versions">client.organization.plugins.versions.<a href="./src/anthropic/resources/organization/plugins/versions.py">create</a>(plugin_id, \*\*<a href="src/anthropic/types/organization/plugins/version_create_params.py">params</a>) -> <a href="./src/anthropic/types/organization/plugins/plugin_version.py">PluginVersion</a></code>
- <code title="get /v1/organizations/plugins/{plugin_id}/versions/{version}">client.organization.plugins.versions.<a href="./src/anthropic/resources/organization/plugins/versions.py">retrieve</a>(version, \*, plugin_id, \*\*<a href="src/anthropic/types/organization/plugins/version_retrieve_params.py">params</a>) -> <a href="./src/anthropic/types/organization/plugins/plugin_version.py">PluginVersion</a></code>
- <code title="get /v1/organizations/plugins/{plugin_id}/versions">client.organization.plugins.versions.<a href="./src/anthropic/resources/organization/plugins/versions.py">list</a>(plugin_id, \*\*<a href="src/anthropic/types/organization/plugins/version_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/plugins/plugin_version.py">SyncPageCursor[PluginVersion]</a></code>
- <code title="get /v1/organizations/plugins/{plugin_id}/versions/{version}/content">client.organization.plugins.versions.<a href="./src/anthropic/resources/organization/plugins/versions.py">download</a>(version, \*, plugin_id, \*\*<a href="src/anthropic/types/organization/plugins/version_download_params.py">params</a>) -> BinaryAPIResponse</code>

### InstallationSettings

Types:

```python
from anthropic.types.organization.plugins import (
    DeletedPluginInstallationSetting,
    PluginInstallationSetting,
)
```

Methods:

- <code title="post /v1/organizations/plugins/{plugin_id}/installation_settings/{target}">client.organization.plugins.installation_settings.<a href="./src/anthropic/resources/organization/plugins/installation_settings.py">update</a>(target, \*, plugin_id, \*\*<a href="src/anthropic/types/organization/plugins/installation_setting_update_params.py">params</a>) -> <a href="./src/anthropic/types/organization/plugins/plugin_installation_setting.py">PluginInstallationSetting</a></code>
- <code title="get /v1/organizations/plugins/{plugin_id}/installation_settings">client.organization.plugins.installation_settings.<a href="./src/anthropic/resources/organization/plugins/installation_settings.py">list</a>(plugin_id, \*\*<a href="src/anthropic/types/organization/plugins/installation_setting_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/plugins/plugin_installation_setting.py">SyncPageCursor[PluginInstallationSetting]</a></code>
- <code title="delete /v1/organizations/plugins/{plugin_id}/installation_settings/{target}">client.organization.plugins.installation_settings.<a href="./src/anthropic/resources/organization/plugins/installation_settings.py">remove</a>(target, \*, plugin_id) -> <a href="./src/anthropic/types/organization/plugins/deleted_plugin_installation_setting.py">DeletedPluginInstallationSetting</a></code>

### Shares

Types:

```python
from anthropic.types.organization.plugins import PluginShare
```

Methods:

- <code title="get /v1/organizations/plugins/{plugin_id}/shares">client.organization.plugins.shares.<a href="./src/anthropic/resources/organization/plugins/shares.py">list</a>(plugin_id, \*\*<a href="src/anthropic/types/organization/plugins/share_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/plugins/plugin_share.py">SyncPageCursor[PluginShare]</a></code>

## PluginMarketplaces

Types:

```python
from anthropic.types.organization import (
    PluginMarketplace,
    PluginMarketplaceSource,
    PluginMarketplaceValidationPluginErrorObject,
    PluginMarketplaceValidationPluginWarning,
    PluginMarketplaceValidationPluginWarnings,
    PluginMarketplaceValidationReport,
)
```

Methods:

- <code title="get /v1/organizations/plugin_marketplaces/{marketplace_id}">client.organization.plugin_marketplaces.<a href="./src/anthropic/resources/organization/plugin_marketplaces.py">retrieve</a>(marketplace_id, \*\*<a href="src/anthropic/types/organization/plugin_marketplace_retrieve_params.py">params</a>) -> <a href="./src/anthropic/types/organization/plugin_marketplace.py">PluginMarketplace</a></code>
- <code title="post /v1/organizations/plugin_marketplaces/{marketplace_id}">client.organization.plugin_marketplaces.<a href="./src/anthropic/resources/organization/plugin_marketplaces.py">update</a>(marketplace_id, \*\*<a href="src/anthropic/types/organization/plugin_marketplace_update_params.py">params</a>) -> <a href="./src/anthropic/types/organization/plugin_marketplace.py">PluginMarketplace</a></code>
- <code title="get /v1/organizations/plugin_marketplaces">client.organization.plugin_marketplaces.<a href="./src/anthropic/resources/organization/plugin_marketplaces.py">list</a>(\*\*<a href="src/anthropic/types/organization/plugin_marketplace_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/plugin_marketplace.py">SyncPageCursor[PluginMarketplace]</a></code>
- <code title="post /v1/organizations/plugin_marketplaces/validate_archive">client.organization.plugin_marketplaces.<a href="./src/anthropic/resources/organization/plugin_marketplaces.py">validate_archive</a>(\*\*<a href="src/anthropic/types/organization/plugin_marketplace_validate_archive_params.py">params</a>) -> <a href="./src/anthropic/types/organization/plugin_marketplace_validation_report.py">PluginMarketplaceValidationReport</a></code>
- <code title="post /v1/organizations/plugin_marketplaces/validate_repository">client.organization.plugin_marketplaces.<a href="./src/anthropic/resources/organization/plugin_marketplaces.py">validate_repository</a>(\*\*<a href="src/anthropic/types/organization/plugin_marketplace_validate_repository_params.py">params</a>) -> <a href="./src/anthropic/types/organization/plugin_marketplace_validation_report.py">PluginMarketplaceValidationReport</a></code>

## TelemetryDestinations

Types:

```python
from anthropic.types.organization import (
    DeletedTelemetryDestination,
    TelemetryDestination,
    TelemetryDestinationContentMode,
    TelemetryDestinationDeliveryHealth,
    TelemetryDestinationDisabledReason,
    TelemetryDestinationDisabledReasonCaller,
    TelemetryDestinationDisabledReasonInvalidAddress,
    TelemetryDestinationDisabledReasonRedirect,
    TelemetryDestinationDisabledReasonSustainedFailure,
    TelemetryDestinationSignalDeliveryHealth,
    TelemetryDestinationState,
    TelemetryDestinationStateDisabled,
    TelemetryDestinationStateDisabledParams,
    TelemetryDestinationStateEnabled,
    TelemetryDestinationStateEnabledParams,
    TelemetryDestinationStateParams,
    TelemetryDestinationTestFailure,
    TelemetryDestinationTestResponse,
    TelemetryDestinationTestResult,
    TelemetryDestinationTestSuccess,
    TelemetryDestinationTraces,
    TelemetryDestinationTracesParams,
    TelemetryDestinationWorkspaces,
    TelemetryDestinationWorkspacesAll,
    TelemetryDestinationWorkspacesAllParams,
    TelemetryDestinationWorkspacesExclude,
    TelemetryDestinationWorkspacesExcludeParams,
    TelemetryDestinationWorkspacesInclude,
    TelemetryDestinationWorkspacesIncludeParams,
    TelemetryDestinationWorkspacesParams,
)
```

Methods:

- <code title="post /v1/organizations/telemetry_destinations">client.organization.telemetry_destinations.<a href="./src/anthropic/resources/organization/telemetry_destinations/telemetry_destinations.py">create</a>(\*\*<a href="src/anthropic/types/organization/telemetry_destination_create_params.py">params</a>) -> <a href="./src/anthropic/types/organization/telemetry_destination.py">TelemetryDestination</a></code>
- <code title="get /v1/organizations/telemetry_destinations/{destination_id}">client.organization.telemetry_destinations.<a href="./src/anthropic/resources/organization/telemetry_destinations/telemetry_destinations.py">retrieve</a>(destination_id) -> <a href="./src/anthropic/types/organization/telemetry_destination.py">TelemetryDestination</a></code>
- <code title="post /v1/organizations/telemetry_destinations/{destination_id}">client.organization.telemetry_destinations.<a href="./src/anthropic/resources/organization/telemetry_destinations/telemetry_destinations.py">update</a>(destination_id, \*\*<a href="src/anthropic/types/organization/telemetry_destination_update_params.py">params</a>) -> <a href="./src/anthropic/types/organization/telemetry_destination.py">TelemetryDestination</a></code>
- <code title="get /v1/organizations/telemetry_destinations">client.organization.telemetry_destinations.<a href="./src/anthropic/resources/organization/telemetry_destinations/telemetry_destinations.py">list</a>(\*\*<a href="src/anthropic/types/organization/telemetry_destination_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/telemetry_destination.py">SyncPageCursor[TelemetryDestination]</a></code>
- <code title="delete /v1/organizations/telemetry_destinations/{destination_id}">client.organization.telemetry_destinations.<a href="./src/anthropic/resources/organization/telemetry_destinations/telemetry_destinations.py">delete</a>(destination_id) -> <a href="./src/anthropic/types/organization/deleted_telemetry_destination.py">DeletedTelemetryDestination</a></code>
- <code title="post /v1/organizations/telemetry_destinations/{destination_id}/test">client.organization.telemetry_destinations.<a href="./src/anthropic/resources/organization/telemetry_destinations/telemetry_destinations.py">test</a>(destination_id) -> <a href="./src/anthropic/types/organization/telemetry_destination_test_response.py">TelemetryDestinationTestResponse</a></code>

### Workspaces

Types:

```python
from anthropic.types.organization.telemetry_destinations import (
    DeletedTelemetryDestinationWorkspace,
    TelemetryDestinationWorkspace,
)
```

Methods:

- <code title="get /v1/organizations/telemetry_destinations/{destination_id}/workspaces">client.organization.telemetry_destinations.workspaces.<a href="./src/anthropic/resources/organization/telemetry_destinations/workspaces.py">list</a>(destination_id, \*\*<a href="src/anthropic/types/organization/telemetry_destinations/workspace_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/telemetry_destinations/telemetry_destination_workspace.py">SyncPageCursor[TelemetryDestinationWorkspace]</a></code>
- <code title="post /v1/organizations/telemetry_destinations/{destination_id}/workspaces/{workspace_id}">client.organization.telemetry_destinations.workspaces.<a href="./src/anthropic/resources/organization/telemetry_destinations/workspaces.py">add</a>(workspace_id, \*, destination_id) -> <a href="./src/anthropic/types/organization/telemetry_destinations/telemetry_destination_workspace.py">TelemetryDestinationWorkspace</a></code>
- <code title="delete /v1/organizations/telemetry_destinations/{destination_id}/workspaces/{workspace_id}">client.organization.telemetry_destinations.workspaces.<a href="./src/anthropic/resources/organization/telemetry_destinations/workspaces.py">remove</a>(workspace_id, \*, destination_id) -> <a href="./src/anthropic/types/organization/telemetry_destinations/deleted_telemetry_destination_workspace.py">DeletedTelemetryDestinationWorkspace</a></code>

## Academy

### Enrollments

Types:

```python
from anthropic.types.organization.academy import (
    AcademyEnrollment,
    AcademyEnrollmentCompletedStatus,
    AcademyEnrollmentEnrolledStatus,
    AcademyEnrollmentInProgressStatus,
    AcademyEnrollmentStatus,
    AcademyEnrollmentUserActor,
    AcademyEnrollmentWithdrawnStatus,
)
```

Methods:

- <code title="get /v1/organizations/academy/enrollments">client.organization.academy.enrollments.<a href="./src/anthropic/resources/organization/academy/enrollments.py">list</a>(\*\*<a href="src/anthropic/types/organization/academy/enrollment_list_params.py">params</a>) -> <a href="./src/anthropic/types/organization/academy/academy_enrollment.py">SyncPageCursor[AcademyEnrollment]</a></code>

# Beta

Types:

```python
from anthropic.types import (
    AnthropicBetaParam,
    BetaAPIErrorObject,
    BetaAuthenticationErrorObject,
    BetaBillingErrorObject,
    BetaCMEKNotRuledOutErrorDetails,
    BetaCMEKOperationUnsupportedErrorDetails,
    BetaCredentialAlreadyExistsErrorDetails,
    BetaCredentialAuthRequiredErrorDetails,
    BetaCredentialHostInUseErrorDetails,
    BetaCredentialHostNotAllowedErrorDetails,
    BetaCredentialHostRestrictedErrorDetails,
    BetaCredentialLimitExceededErrorDetails,
    BetaCredentialReadOnlyErrorDetails,
    BetaCurrency,
    BetaErrorObject,
    BetaErrorResponse,
    BetaExternalKeyNotFoundErrorDetails,
    BetaExternalKeyProviderMismatchErrorDetails,
    BetaGatewayTimeoutErrorObject,
    BetaGCPProjectControlledByAnotherOrganizationErrorDetails,
    BetaGCPProjectNotVerifiedErrorDetails,
    BetaInvalidRequestErrorObject,
    BetaIPNotInAllowedRangeErrorDetails,
    BetaMCPServerNameInvalidErrorDetails,
    BetaMonetaryAmount,
    BetaMonetaryAmountParam,
    BetaNotFoundErrorObject,
    BetaOrganizationMCPServersDisabledErrorDetails,
    BetaOrganizationNotEnrolledInBetaErrorDetails,
    BetaOverloadedErrorObject,
    BetaPermissionErrorObject,
    BetaRateLimitErrorObject,
    BetaRegionNotSupportedErrorDetails,
    BetaRemoteSessionsNotEnabledErrorDetails,
    BetaRequestBodyTimeoutErrorDetails,
    BetaStorageInUseErrorDetails,
    BetaStorageNotApprovedErrorDetails,
    BetaError,
    BetaAPIError,
    BetaAuthenticationError,
    BetaInvalidRequestError,
    BetaBillingError,
    BetaGatewayTimeoutError,
    BetaNotFoundError,
    BetaOverloadedError,
    BetaPermissionError,
    BetaRateLimitError,
    BetaCMEKNotRuledOutError,
    BetaCMEKOperationUnsupportedError,
    BetaCredentialAuthRequiredError,
    BetaCredentialHostNotAllowedError,
    BetaCredentialHostRestrictedError,
    BetaCredentialLimitExceededError,
    BetaCredentialReadOnlyError,
    BetaExternalKeyNotFoundError,
    BetaExternalKeyProviderMismatchError,
    BetaGCPProjectNotVerifiedError,
    BetaMCPServerNameInvalidError,
    BetaOrganizationNotEnrolledInBetaError,
    BetaRegionNotSupportedError,
    BetaRequestBodyTimeoutError,
    BetaStorageNotApprovedError,
    BetaIPNotInAllowedRangeError,
    BetaOrganizationMCPServersDisabledError,
    BetaRemoteSessionsNotEnabledError,
    BetaCredentialAlreadyExistsError,
    BetaCredentialHostInUseError,
    BetaGCPProjectControlledByAnotherOrganizationError,
    BetaStorageInUseError,
)
```

## Models

Types:

```python
from anthropic.types.beta import (
    BetaCapabilitySupport,
    BetaCompactionCapability,
    BetaContextManagementCapability,
    BetaEffortCapability,
    BetaModelCapabilities,
    BetaModelInfo,
    BetaModelLine,
    BetaServerToolsCapability,
    BetaThinkingCapability,
    BetaThinkingTypes,
)
```

Methods:

- <code title="get /v1/models/{model_id}">client.beta.models.<a href="./src/anthropic/resources/beta/models.py">retrieve</a>(model_id) -> <a href="./src/anthropic/types/beta/beta_model_info.py">BetaModelInfo</a></code>
- <code title="get /v1/models">client.beta.models.<a href="./src/anthropic/resources/beta/models.py">list</a>(\*\*<a href="src/anthropic/types/beta/model_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_model_info.py">SyncPage[BetaModelInfo]</a></code>

## Messages

Types:

```python
from anthropic.types.beta import (
    BetaAdvisorMessageIterationUsage,
    BetaAdvisorRedactedResultBlock,
    BetaAdvisorRedactedResultBlockParam,
    BetaAdvisorResultBlock,
    BetaAdvisorResultBlockParam,
    BetaAdvisorTool20260301,
    BetaAdvisorTool20260301Param,
    BetaAdvisorToolResultBlock,
    BetaAdvisorToolResultBlockParam,
    BetaAdvisorToolResultErrorObject,
    BetaAdvisorToolResultErrorParam,
    BetaAllThinkingTurnsParam,
    BetaAssistantMessageParam,
    BetaBase64ImageSource,
    BetaBase64ImageSourceParam,
    BetaBase64PDFSource,
    BetaBase64PDFSourceParam,
    BetaBashCodeExecutionOutputBlock,
    BetaBashCodeExecutionOutputBlockParam,
    BetaBashCodeExecutionResultBlock,
    BetaBashCodeExecutionResultBlockParam,
    BetaBashCodeExecutionToolResultBlock,
    BetaBashCodeExecutionToolResultBlockParam,
    BetaBashCodeExecutionToolResultErrorObject,
    BetaBashCodeExecutionToolResultErrorParam,
    BetaBillTo,
    BetaBillingPolicyParam,
    BetaBrowserClickTarget,
    BetaBrowserCloseTabConfig,
    BetaBrowserCloseTabConfigParam,
    BetaBrowserCloseTabInput,
    BetaBrowserCloseTabToolUseBlock,
    BetaBrowserCoordinateTarget,
    BetaBrowserDoubleClickConfig,
    BetaBrowserDoubleClickConfigParam,
    BetaBrowserDoubleClickInput,
    BetaBrowserDoubleClickToolUseBlock,
    BetaBrowserFileUploadConfig,
    BetaBrowserFileUploadConfigParam,
    BetaBrowserFileUploadInput,
    BetaBrowserFileUploadToolUseBlock,
    BetaBrowserFindConfig,
    BetaBrowserFindConfigParam,
    BetaBrowserFindInput,
    BetaBrowserFindToolUseBlock,
    BetaBrowserFormInputConfig,
    BetaBrowserFormInputConfigParam,
    BetaBrowserFormInputInput,
    BetaBrowserFormInputToolUseBlock,
    BetaBrowserFormInputValue,
    BetaBrowserGetPageTextConfig,
    BetaBrowserGetPageTextConfigParam,
    BetaBrowserGetPageTextInput,
    BetaBrowserGetPageTextToolUseBlock,
    BetaBrowserHoldKeyConfig,
    BetaBrowserHoldKeyConfigParam,
    BetaBrowserHoldKeyInput,
    BetaBrowserHoldKeyToolUseBlock,
    BetaBrowserHoverConfig,
    BetaBrowserHoverConfigParam,
    BetaBrowserHoverInput,
    BetaBrowserHoverToolUseBlock,
    BetaBrowserJavascriptExecConfig,
    BetaBrowserJavascriptExecConfigParam,
    BetaBrowserJavascriptExecInput,
    BetaBrowserJavascriptExecToolUseBlock,
    BetaBrowserKeyConfig,
    BetaBrowserKeyConfigParam,
    BetaBrowserKeyInput,
    BetaBrowserKeyToolUseBlock,
    BetaBrowserLeftClickConfig,
    BetaBrowserLeftClickConfigParam,
    BetaBrowserLeftClickDragConfig,
    BetaBrowserLeftClickDragConfigParam,
    BetaBrowserLeftClickDragInput,
    BetaBrowserLeftClickDragToolUseBlock,
    BetaBrowserLeftClickInput,
    BetaBrowserLeftClickToolUseBlock,
    BetaBrowserLeftMouseDownConfig,
    BetaBrowserLeftMouseDownConfigParam,
    BetaBrowserLeftMouseDownInput,
    BetaBrowserLeftMouseDownToolUseBlock,
    BetaBrowserLeftMouseUpConfig,
    BetaBrowserLeftMouseUpConfigParam,
    BetaBrowserLeftMouseUpInput,
    BetaBrowserLeftMouseUpToolUseBlock,
    BetaBrowserListTabsConfig,
    BetaBrowserListTabsConfigParam,
    BetaBrowserListTabsInput,
    BetaBrowserListTabsToolUseBlock,
    BetaBrowserMemberInput,
    BetaBrowserMemberName,
    BetaBrowserMiddleClickConfig,
    BetaBrowserMiddleClickConfigParam,
    BetaBrowserMiddleClickInput,
    BetaBrowserMiddleClickToolUseBlock,
    BetaBrowserMouseMoveConfig,
    BetaBrowserMouseMoveConfigParam,
    BetaBrowserMouseMoveInput,
    BetaBrowserMouseMoveToolUseBlock,
    BetaBrowserNavigateConfig,
    BetaBrowserNavigateConfigParam,
    BetaBrowserNavigateInput,
    BetaBrowserNavigateToolUseBlock,
    BetaBrowserNewTabConfig,
    BetaBrowserNewTabConfigParam,
    BetaBrowserNewTabInput,
    BetaBrowserNewTabToolUseBlock,
    BetaBrowserReadConsoleConfig,
    BetaBrowserReadConsoleConfigParam,
    BetaBrowserReadConsoleInput,
    BetaBrowserReadConsoleToolUseBlock,
    BetaBrowserReadNetworkConfig,
    BetaBrowserReadNetworkConfigParam,
    BetaBrowserReadNetworkInput,
    BetaBrowserReadNetworkToolUseBlock,
    BetaBrowserReadPageConfig,
    BetaBrowserReadPageConfigParam,
    BetaBrowserReadPageFilter,
    BetaBrowserReadPageInput,
    BetaBrowserReadPageToolUseBlock,
    BetaBrowserRefTarget,
    BetaBrowserRightClickConfig,
    BetaBrowserRightClickConfigParam,
    BetaBrowserRightClickInput,
    BetaBrowserRightClickToolUseBlock,
    BetaBrowserScreenshotConfig,
    BetaBrowserScreenshotConfigParam,
    BetaBrowserScreenshotInput,
    BetaBrowserScreenshotToolUseBlock,
    BetaBrowserScrollConfig,
    BetaBrowserScrollConfigParam,
    BetaBrowserScrollDirection,
    BetaBrowserScrollInput,
    BetaBrowserScrollToConfig,
    BetaBrowserScrollToConfigParam,
    BetaBrowserScrollToInput,
    BetaBrowserScrollToToolUseBlock,
    BetaBrowserScrollToolUseBlock,
    BetaBrowserStateBlockParam,
    BetaBrowserStateChangeParam,
    BetaBrowserStateChangeDownloadCompletedParam,
    BetaBrowserStateChangeDownloadFailedParam,
    BetaBrowserStateChangeDownloadStartedParam,
    BetaBrowserStateChangeTabOpenedParam,
    BetaBrowserStateTabEntryParam,
    BetaBrowserSwitchTabConfig,
    BetaBrowserSwitchTabConfigParam,
    BetaBrowserSwitchTabInput,
    BetaBrowserSwitchTabToolUseBlock,
    BetaBrowserToolUseBlock,
    BetaBrowserToolset20260801,
    BetaBrowserToolset20260801Param,
    BetaBrowserToolsetConfigs,
    BetaBrowserToolsetConfigsParam,
    BetaBrowserTripleClickConfig,
    BetaBrowserTripleClickConfigParam,
    BetaBrowserTripleClickInput,
    BetaBrowserTripleClickToolUseBlock,
    BetaBrowserTypeConfig,
    BetaBrowserTypeConfigParam,
    BetaBrowserTypeInput,
    BetaBrowserTypeToolUseBlock,
    BetaBrowserWaitConfig,
    BetaBrowserWaitConfigParam,
    BetaBrowserWaitInput,
    BetaBrowserWaitToolUseBlock,
    BetaBrowserZoomConfig,
    BetaBrowserZoomConfigParam,
    BetaBrowserZoomInput,
    BetaBrowserZoomToolUseBlock,
    BetaCacheControlEphemeral,
    BetaCacheControlEphemeralParam,
    BetaCacheCreation,
    BetaCacheMissMessagesChanged,
    BetaCacheMissModelChanged,
    BetaCacheMissPreviousMessageNotFound,
    BetaCacheMissReason,
    BetaCacheMissSystemChanged,
    BetaCacheMissToolsChanged,
    BetaCacheMissUnavailable,
    BetaCitationCharLocation,
    BetaCitationCharLocationParam,
    BetaCitationConfig,
    BetaCitationContentBlockLocation,
    BetaCitationContentBlockLocationParam,
    BetaCitationPageLocation,
    BetaCitationPageLocationParam,
    BetaCitationSearchResultLocation,
    BetaCitationSearchResultLocationParam,
    BetaCitationWebSearchResultLocationParam,
    BetaCitationsConfigParam,
    BetaCitationsConfigParamParam,
    BetaCitationsDelta,
    BetaCitationsWebSearchResultLocation,
    BetaClearThinking20251015EditParam,
    BetaClearThinking20251015EditResponse,
    BetaClearToolUses20250919EditParam,
    BetaClearToolUses20250919EditResponse,
    BetaCodeExecutionOutputBlock,
    BetaCodeExecutionOutputBlockParam,
    BetaCodeExecutionResultBlock,
    BetaCodeExecutionResultBlockParam,
    BetaCodeExecutionTool20250522,
    BetaCodeExecutionTool20250522Param,
    BetaCodeExecutionTool20250825,
    BetaCodeExecutionTool20250825Param,
    BetaCodeExecutionTool20260120,
    BetaCodeExecutionTool20260120Param,
    BetaCodeExecutionTool20260521,
    BetaCodeExecutionTool20260521Param,
    BetaCodeExecutionToolResultBlock,
    BetaCodeExecutionToolResultBlockContent,
    BetaCodeExecutionToolResultBlockParam,
    BetaCodeExecutionToolResultBlockParamContentParam,
    BetaCodeExecutionToolResultErrorCode,
    BetaCodeExecutionToolResultErrorObject,
    BetaCodeExecutionToolResultErrorParam,
    BetaCompact20260112EditParam,
    BetaCompactionBlock,
    BetaCompactionBlockParam,
    BetaCompactionConfigParam,
    BetaCompactionContentBlockDelta,
    BetaCompactionIterationUsage,
    BetaCompactionStopDetails,
    BetaComputerCursorPositionConfig,
    BetaComputerCursorPositionConfigParam,
    BetaComputerCursorPositionInput,
    BetaComputerCursorPositionToolUseBlock,
    BetaComputerDoubleClickConfig,
    BetaComputerDoubleClickConfigParam,
    BetaComputerDoubleClickInput,
    BetaComputerDoubleClickToolUseBlock,
    BetaComputerHoldKeyConfig,
    BetaComputerHoldKeyConfigParam,
    BetaComputerHoldKeyInput,
    BetaComputerHoldKeyToolUseBlock,
    BetaComputerKeyConfig,
    BetaComputerKeyConfigParam,
    BetaComputerKeyInput,
    BetaComputerKeyToolUseBlock,
    BetaComputerLeftClickConfig,
    BetaComputerLeftClickConfigParam,
    BetaComputerLeftClickDragConfig,
    BetaComputerLeftClickDragConfigParam,
    BetaComputerLeftClickDragInput,
    BetaComputerLeftClickDragToolUseBlock,
    BetaComputerLeftClickInput,
    BetaComputerLeftClickToolUseBlock,
    BetaComputerLeftMouseDownConfig,
    BetaComputerLeftMouseDownConfigParam,
    BetaComputerLeftMouseDownInput,
    BetaComputerLeftMouseDownToolUseBlock,
    BetaComputerLeftMouseUpConfig,
    BetaComputerLeftMouseUpConfigParam,
    BetaComputerLeftMouseUpInput,
    BetaComputerLeftMouseUpToolUseBlock,
    BetaComputerMemberInput,
    BetaComputerMemberName,
    BetaComputerMiddleClickConfig,
    BetaComputerMiddleClickConfigParam,
    BetaComputerMiddleClickInput,
    BetaComputerMiddleClickToolUseBlock,
    BetaComputerMouseMoveConfig,
    BetaComputerMouseMoveConfigParam,
    BetaComputerMouseMoveInput,
    BetaComputerMouseMoveToolUseBlock,
    BetaComputerRightClickConfig,
    BetaComputerRightClickConfigParam,
    BetaComputerRightClickInput,
    BetaComputerRightClickToolUseBlock,
    BetaComputerScreenshotConfig,
    BetaComputerScreenshotConfigParam,
    BetaComputerScreenshotInput,
    BetaComputerScreenshotToolUseBlock,
    BetaComputerScrollConfig,
    BetaComputerScrollConfigParam,
    BetaComputerScrollDirection,
    BetaComputerScrollInput,
    BetaComputerScrollToolUseBlock,
    BetaComputerToolUseBlock,
    BetaComputerToolset20260801,
    BetaComputerToolset20260801Param,
    BetaComputerToolsetConfigs,
    BetaComputerToolsetConfigsParam,
    BetaComputerTripleClickConfig,
    BetaComputerTripleClickConfigParam,
    BetaComputerTripleClickInput,
    BetaComputerTripleClickToolUseBlock,
    BetaComputerTypeConfig,
    BetaComputerTypeConfigParam,
    BetaComputerTypeInput,
    BetaComputerTypeToolUseBlock,
    BetaComputerWaitConfig,
    BetaComputerWaitConfigParam,
    BetaComputerWaitInput,
    BetaComputerWaitToolUseBlock,
    BetaComputerZoomConfig,
    BetaComputerZoomConfigParam,
    BetaComputerZoomInput,
    BetaComputerZoomToolUseBlock,
    BetaContainer,
    BetaContainerParams,
    BetaContainerSkill,
    BetaContainerUploadBlock,
    BetaContainerUploadBlockParam,
    BetaContentBlock,
    BetaContentBlockParam,
    BetaContentBlockSourceParam,
    BetaContentBlockSourceContentParam,
    BetaContextManagementConfigParam,
    BetaContextManagementResponse,
    BetaCountTokensContextManagementResponse,
    BetaDiagnostics,
    BetaDiagnosticsParam,
    BetaDirectCaller,
    BetaDirectCallerParam,
    BetaDocumentBlock,
    BetaEncryptedCodeExecutionResultBlock,
    BetaEncryptedCodeExecutionResultBlockParam,
    BetaEndTurnStopDetails,
    BetaFallbackBlock,
    BetaFallbackBlockParam,
    BetaFallbackCreditNotApplied,
    BetaFallbackCreditRedeemed,
    BetaFallbackCreditTokenParam,
    BetaFallbackCreditUsage,
    BetaFallbackInfo,
    BetaFallbackInfoParam,
    BetaFallbackMessageIterationUsage,
    BetaFallbackParam,
    BetaFallbackRefusalTrigger,
    BetaFallbacksParam,
    BetaFileDocumentSourceParam,
    BetaFileImageSourceParam,
    BetaImageBlockParam,
    BetaImageTransformationsParam,
    BetaIncompleteContentBlock,
    BetaIncompleteMCPToolUseBlock,
    BetaIncompleteServerToolUseBlock,
    BetaIncompleteTextBlock,
    BetaIncompleteThinkingBlock,
    BetaIncompleteToolUseBlock,
    BetaInputJSONDelta,
    BetaInputTokensClearAtLeastParam,
    BetaInputTokensTriggerParam,
    BetaInputTransformation,
    BetaIterationsUsage,
    BetaJSONOutputFormatParam,
    BetaMaxTokensStopDetails,
    BetaMCPTool,
    BetaMCPToolConfig,
    BetaMCPToolConfigParam,
    BetaMCPToolDefaultConfig,
    BetaMCPToolDefaultConfigParam,
    BetaMCPToolListingBlock,
    BetaMCPToolListingBlockParam,
    BetaMCPToolParam,
    BetaMCPToolParamParam,
    BetaMCPToolResultBlock,
    BetaMCPToolResultContent,
    BetaMCPToolResultContentParam,
    BetaMCPToolResultImageBlock,
    BetaMCPToolResultImageBlockParam,
    BetaMCPToolUseBlock,
    BetaMCPToolUseBlockParam,
    BetaMCPToolset,
    BetaMCPToolsetParam,
    BetaMemoryTool20250818,
    BetaMemoryTool20250818Param,
    BetaMemoryTool20250818Command,
    BetaMemoryTool20250818CreateCommand,
    BetaMemoryTool20250818DeleteCommand,
    BetaMemoryTool20250818InsertCommand,
    BetaMemoryTool20250818RenameCommand,
    BetaMemoryTool20250818StrReplaceCommand,
    BetaMemoryTool20250818ViewCommand,
    BetaMessage,
    BetaMessageContentParam,
    BetaMessageDeltaUsage,
    BetaMessageIterationUsage,
    BetaMessageParam,
    BetaMessageThreadParam,
    BetaMessageTokensCount,
    BetaMetadataParam,
    BetaModelContextWindowExceededStopDetails,
    BetaOutputConfigParam,
    BetaOutputTokensDetails,
    BetaPauseStopDetails,
    BetaPlainTextSource,
    BetaPlainTextSourceParam,
    BetaRawContentBlockDelta,
    BetaRawContentBlockDeltaEvent,
    BetaRawContentBlockStartEvent,
    BetaRawContentBlockStopEvent,
    BetaRawMessageDeltaEvent,
    BetaRawMessageStartEvent,
    BetaRawMessageStopEvent,
    BetaRawMessageStreamEvent,
    BetaRedactedThinkingBlock,
    BetaRedactedThinkingBlockParam,
    BetaRefusalStopDetails,
    BetaRefusalStopDetailsResumption,
    BetaRequestDocumentBlockParam,
    BetaRequestMCPServerToolConfigurationParam,
    BetaRequestMCPServerURLDefinitionParam,
    BetaRequestMCPToolResultBlockParam,
    BetaRequestToolAdditionBlockParam,
    BetaRequestToolRemovalBlockParam,
    BetaResponseTool,
    BetaResponseToolAdditionBlock,
    BetaResponseToolChangeMCPToolReference,
    BetaResponseToolChangeMCPToolsetReference,
    BetaResponseToolChangeToolReference,
    BetaResponseToolInputSchema,
    BetaResponseToolRemovalBlock,
    BetaResponseToolUnion,
    BetaResumptionAvailable,
    BetaResumptionAvailableOnOtherModel,
    BetaResumptionDisabledParam,
    BetaResumptionEnabledParam,
    BetaResumptionParam,
    BetaResumptionRequestChangedErrorDetails,
    BetaResumptionTokenCheckUnavailableErrorDetails,
    BetaResumptionTokenInvalidErrorDetails,
    BetaResumptionTokenRequiredErrorDetails,
    BetaResumptionTokenUnusableErrorDetails,
    BetaResumptionUnavailable,
    BetaSchemaEnforcementFailedStopDetails,
    BetaSearchResultBlockParam,
    BetaServerTimeoutStopDetails,
    BetaServerToolCaller,
    BetaServerToolCallerParam,
    BetaServerToolCaller20260120,
    BetaServerToolCaller20260120Param,
    BetaServerToolUsage,
    BetaServerToolUseBlock,
    BetaServerToolUseBlockParam,
    BetaSignatureDelta,
    BetaSkillParams,
    BetaStopDetails,
    BetaStopDetailsResumption,
    BetaStopReason,
    BetaStopSequenceStopDetails,
    BetaSystemMessageOutputConfigParam,
    BetaSystemMessageParam,
    BetaTextBlock,
    BetaTextBlockParam,
    BetaTextCitation,
    BetaTextCitationParam,
    BetaTextDelta,
    BetaTextEditorCodeExecutionCreateResultBlock,
    BetaTextEditorCodeExecutionCreateResultBlockParam,
    BetaTextEditorCodeExecutionStrReplaceResultBlock,
    BetaTextEditorCodeExecutionStrReplaceResultBlockParam,
    BetaTextEditorCodeExecutionToolResultBlock,
    BetaTextEditorCodeExecutionToolResultBlockParam,
    BetaTextEditorCodeExecutionToolResultErrorObject,
    BetaTextEditorCodeExecutionToolResultErrorParam,
    BetaTextEditorCodeExecutionViewResultBlock,
    BetaTextEditorCodeExecutionViewResultBlockParam,
    BetaThinkingBlock,
    BetaThinkingBlockBindingParam,
    BetaThinkingBlockParam,
    BetaThinkingConfigAdaptiveParam,
    BetaThinkingConfigBetweenToolsParam,
    BetaThinkingConfigDisabledParam,
    BetaThinkingConfigEnabledParam,
    BetaThinkingConfigParam,
    BetaThinkingDelta,
    BetaThinkingDroppedInputTransformation,
    BetaThinkingMismatchAllowedInputTransformation,
    BetaThinkingPrefixMismatchBehavior,
    BetaThinkingTurnsParam,
    BetaThreadContinueParams,
    BetaThreadCreateParams,
    BetaTokenTaskBudgetParam,
    BetaToolParam,
    BetaToolBash20241022,
    BetaToolBash20241022Param,
    BetaToolBash20250124,
    BetaToolBash20250124Param,
    BetaToolChangeMCPToolReferenceParam,
    BetaToolChangeMCPToolsetReferenceParam,
    BetaToolChangeToolDefinition,
    BetaToolChangeToolDefinitionParam,
    BetaToolChangeToolReferenceParam,
    BetaToolChoiceParam,
    BetaToolChoiceAnyParam,
    BetaToolChoiceAutoParam,
    BetaToolChoiceNoneParam,
    BetaToolChoiceToolParam,
    BetaToolComputerUse20241022,
    BetaToolComputerUse20241022Param,
    BetaToolComputerUse20250124,
    BetaToolComputerUse20250124Param,
    BetaToolComputerUse20251124,
    BetaToolComputerUse20251124Param,
    BetaToolReferenceBlock,
    BetaToolReferenceBlockParam,
    BetaToolResultBlockParam,
    BetaToolSearchToolBm25_20251119,
    BetaToolSearchToolBm25_20251119Param,
    BetaToolSearchToolRegex20251119,
    BetaToolSearchToolRegex20251119Param,
    BetaToolSearchToolResultBlock,
    BetaToolSearchToolResultBlockParam,
    BetaToolSearchToolResultErrorObject,
    BetaToolSearchToolResultErrorParam,
    BetaToolSearchToolSearchResultBlock,
    BetaToolSearchToolSearchResultBlockParam,
    BetaToolTextEditor20241022,
    BetaToolTextEditor20241022Param,
    BetaToolTextEditor20250124,
    BetaToolTextEditor20250124Param,
    BetaToolTextEditor20250429,
    BetaToolTextEditor20250429Param,
    BetaToolTextEditor20250728,
    BetaToolTextEditor20250728Param,
    BetaToolUnionParam,
    BetaToolUseBlock,
    BetaToolUseBlockParam,
    BetaToolUseCaller,
    BetaToolUseStopDetails,
    BetaToolUsesKeepParam,
    BetaToolUsesTriggerParam,
    BetaToolsetToolUseBlock,
    BetaURLImageSourceParam,
    BetaURLPDFSourceParam,
    BetaUsage,
    BetaUserLocation,
    BetaUserLocationParam,
    BetaUserMessageParam,
    BetaWaitTool20261101,
    BetaWaitTool20261101Param,
    BetaWebFetchBlock,
    BetaWebFetchBlockParam,
    BetaWebFetchTool20250910,
    BetaWebFetchTool20250910Param,
    BetaWebFetchTool20260209,
    BetaWebFetchTool20260209Param,
    BetaWebFetchTool20260309,
    BetaWebFetchTool20260309Param,
    BetaWebFetchTool20260318,
    BetaWebFetchTool20260318Param,
    BetaWebFetchToolResultBlock,
    BetaWebFetchToolResultBlockParam,
    BetaWebFetchToolResultErrorBlock,
    BetaWebFetchToolResultErrorBlockParam,
    BetaWebFetchToolResultErrorCode,
    BetaWebFetchURLSourceAll,
    BetaWebFetchURLSourceAllParam,
    BetaWebFetchURLSourceExcept,
    BetaWebFetchURLSourceExceptParam,
    BetaWebFetchURLSourceNone,
    BetaWebFetchURLSourceNoneParam,
    BetaWebFetchURLSourceOnly,
    BetaWebFetchURLSourceOnlyParam,
    BetaWebFetchURLSourceToolReference,
    BetaWebFetchURLSourceToolReferenceParam,
    BetaWebFetchURLSources,
    BetaWebFetchURLSourcesParam,
    BetaWebSearchResultBlock,
    BetaWebSearchResultBlockParam,
    BetaWebSearchTool20250305,
    BetaWebSearchTool20250305Param,
    BetaWebSearchTool20260209,
    BetaWebSearchTool20260209Param,
    BetaWebSearchTool20260318,
    BetaWebSearchTool20260318Param,
    BetaWebSearchToolRequestErrorObjectParam,
    BetaWebSearchToolResultBlock,
    BetaWebSearchToolResultBlockContent,
    BetaWebSearchToolResultBlockParam,
    BetaWebSearchToolResultBlockParamContentParam,
    BetaWebSearchToolResultErrorCode,
    BetaWebSearchToolResultErrorObject,
    BetaWebSearchToolResultError,
    BetaWebSearchToolRequestErrorParam,
    BetaCodeExecutionToolResultError,
    BetaBashCodeExecutionToolResultError,
    BetaTextEditorCodeExecutionToolResultError,
    BetaToolSearchToolResultError,
    BetaAdvisorToolResultError,
    BetaResponseToolUseBlockUnion,
    BetaResponseBrowserToolUseBlock,
    BetaResponseBrowserCloseTabToolUseBlock,
    BetaResponseBrowserDoubleClickToolUseBlock,
    BetaResponseBrowserFileUploadToolUseBlock,
    BetaResponseBrowserFindToolUseBlock,
    BetaResponseBrowserFormInputToolUseBlock,
    BetaResponseBrowserGetPageTextToolUseBlock,
    BetaResponseBrowserHoldKeyToolUseBlock,
    BetaResponseBrowserHoverToolUseBlock,
    BetaResponseBrowserJavascriptExecToolUseBlock,
    BetaResponseBrowserKeyToolUseBlock,
    BetaResponseBrowserLeftClickDragToolUseBlock,
    BetaResponseBrowserLeftClickToolUseBlock,
    BetaResponseBrowserLeftMouseDownToolUseBlock,
    BetaResponseBrowserLeftMouseUpToolUseBlock,
    BetaResponseBrowserListTabsToolUseBlock,
    BetaResponseBrowserMiddleClickToolUseBlock,
    BetaResponseBrowserMouseMoveToolUseBlock,
    BetaResponseBrowserNavigateToolUseBlock,
    BetaResponseBrowserNewTabToolUseBlock,
    BetaResponseBrowserReadConsoleToolUseBlock,
    BetaResponseBrowserReadNetworkToolUseBlock,
    BetaResponseBrowserReadPageToolUseBlock,
    BetaResponseBrowserRightClickToolUseBlock,
    BetaResponseBrowserScreenshotToolUseBlock,
    BetaResponseBrowserScrollToToolUseBlock,
    BetaResponseBrowserScrollToolUseBlock,
    BetaResponseBrowserSwitchTabToolUseBlock,
    BetaResponseBrowserTripleClickToolUseBlock,
    BetaResponseBrowserTypeToolUseBlock,
    BetaResponseBrowserWaitToolUseBlock,
    BetaResponseBrowserZoomToolUseBlock,
    BetaResponseComputerToolUseBlock,
    BetaResponseComputerCursorPositionToolUseBlock,
    BetaResponseComputerDoubleClickToolUseBlock,
    BetaResponseComputerHoldKeyToolUseBlock,
    BetaResponseComputerKeyToolUseBlock,
    BetaResponseComputerLeftClickDragToolUseBlock,
    BetaResponseComputerLeftClickToolUseBlock,
    BetaResponseComputerLeftMouseDownToolUseBlock,
    BetaResponseComputerLeftMouseUpToolUseBlock,
    BetaResponseComputerMiddleClickToolUseBlock,
    BetaResponseComputerMouseMoveToolUseBlock,
    BetaResponseComputerRightClickToolUseBlock,
    BetaResponseComputerScreenshotToolUseBlock,
    BetaResponseComputerScrollToolUseBlock,
    BetaResponseComputerTripleClickToolUseBlock,
    BetaResponseComputerTypeToolUseBlock,
    BetaResponseComputerWaitToolUseBlock,
    BetaResponseComputerZoomToolUseBlock,
    BetaResumptionRequestChangedError,
    BetaResumptionTokenInvalidError,
    BetaResumptionTokenRequiredError,
    BetaResumptionTokenUnusableError,
    BetaResumptionTokenCheckUnavailableError,
)
```

Methods:

- <code title="post /v1/messages">client.beta.messages.<a href="./src/anthropic/resources/beta/messages/messages.py">create</a>(\*\*<a href="src/anthropic/types/beta/message_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_message.py">BetaMessage</a></code>
- <code title="post /v1/messages/count_tokens">client.beta.messages.<a href="./src/anthropic/resources/beta/messages/messages.py">count_tokens</a>(\*\*<a href="src/anthropic/types/beta/message_count_tokens_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_message_tokens_count.py">BetaMessageTokensCount</a></code>

### Batches

Types:

```python
from anthropic.types.beta.messages import (
    BetaDeletedMessageBatch,
    BetaMessageBatch,
    BetaMessageBatchCanceledResult,
    BetaMessageBatchErroredResult,
    BetaMessageBatchExpiredResult,
    BetaMessageBatchIndividualResponse,
    BetaMessageBatchRequestCounts,
    BetaMessageBatchResult,
    BetaMessageBatchSucceededResult,
)
```

Methods:

- <code title="post /v1/messages/batches">client.beta.messages.batches.<a href="./src/anthropic/resources/beta/messages/batches.py">create</a>(\*\*<a href="src/anthropic/types/beta/messages/batch_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/messages/beta_message_batch.py">BetaMessageBatch</a></code>
- <code title="get /v1/messages/batches/{message_batch_id}">client.beta.messages.batches.<a href="./src/anthropic/resources/beta/messages/batches.py">retrieve</a>(message_batch_id) -> <a href="./src/anthropic/types/beta/messages/beta_message_batch.py">BetaMessageBatch</a></code>
- <code title="get /v1/messages/batches">client.beta.messages.batches.<a href="./src/anthropic/resources/beta/messages/batches.py">list</a>(\*\*<a href="src/anthropic/types/beta/messages/batch_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/messages/beta_message_batch.py">SyncPage[BetaMessageBatch]</a></code>
- <code title="delete /v1/messages/batches/{message_batch_id}">client.beta.messages.batches.<a href="./src/anthropic/resources/beta/messages/batches.py">delete</a>(message_batch_id) -> <a href="./src/anthropic/types/beta/messages/beta_deleted_message_batch.py">BetaDeletedMessageBatch</a></code>
- <code title="post /v1/messages/batches/{message_batch_id}/cancel">client.beta.messages.batches.<a href="./src/anthropic/resources/beta/messages/batches.py">cancel</a>(message_batch_id) -> <a href="./src/anthropic/types/beta/messages/beta_message_batch.py">BetaMessageBatch</a></code>
- <code title="get /v1/messages/batches/{message_batch_id}/results">client.beta.messages.batches.<a href="./src/anthropic/resources/beta/messages/batches.py">results</a>(message_batch_id) -> <a href="./src/anthropic/types/beta/messages/beta_message_batch_individual_response.py">JSONLDecoder[BetaMessageBatchIndividualResponse]</a></code>

## Agents

Types:

```python
from anthropic.types.beta import (
    BetaManagedAgentsAdvisor,
    BetaManagedAgentsAgent,
    BetaManagedAgentsAgentReference,
    BetaManagedAgentsAgentToolConfig,
    BetaManagedAgentsAgentToolConfigParams,
    BetaManagedAgentsAgentToolsetDefaultConfig,
    BetaManagedAgentsAgentToolsetDefaultConfigParams,
    BetaManagedAgentsAgentToolset20260401,
    BetaManagedAgentsAgentToolset20260401BashInput,
    BetaManagedAgentsAgentToolset20260401EditInput,
    BetaManagedAgentsAgentToolset20260401GlobInput,
    BetaManagedAgentsAgentToolset20260401GrepInput,
    BetaManagedAgentsAgentToolset20260401Params,
    BetaManagedAgentsAgentToolset20260401ReadInput,
    BetaManagedAgentsAgentToolset20260401WriteInput,
    BetaManagedAgentsAlwaysAllowPolicy,
    BetaManagedAgentsAlwaysAllowPolicyParam,
    BetaManagedAgentsAlwaysAskPolicy,
    BetaManagedAgentsAlwaysAskPolicyParam,
    BetaManagedAgentsAnthropicSkill,
    BetaManagedAgentsAnthropicSkillParams,
    BetaManagedAgentsAutoPolicy,
    BetaManagedAgentsAutoPolicyParam,
    BetaManagedAgentsAWSRoleExecutionIdentity,
    BetaManagedAgentsAWSRoleExecutionIdentityParams,
    BetaManagedAgentsBashToolConfig,
    BetaManagedAgentsBashToolConfigParams,
    BetaManagedAgentsCustomSkill,
    BetaManagedAgentsCustomSkillParams,
    BetaManagedAgentsCustomTool,
    BetaManagedAgentsCustomToolInputSchema,
    BetaManagedAgentsCustomToolInputSchemaParam,
    BetaManagedAgentsCustomToolParams,
    BetaManagedAgentsEditToolConfig,
    BetaManagedAgentsEditToolConfigParams,
    BetaManagedAgentsEffortHigh,
    BetaManagedAgentsEffortHighParam,
    BetaManagedAgentsEffortLow,
    BetaManagedAgentsEffortLowParam,
    BetaManagedAgentsEffortMax,
    BetaManagedAgentsEffortMaxParam,
    BetaManagedAgentsEffortMedium,
    BetaManagedAgentsEffortMediumParam,
    BetaManagedAgentsEffortXhigh,
    BetaManagedAgentsEffortXhighParam,
    BetaManagedAgentsExecutionIdentity,
    BetaManagedAgentsExecutionIdentityParams,
    BetaManagedAgentsGlobToolConfig,
    BetaManagedAgentsGlobToolConfigParams,
    BetaManagedAgentsGrepToolConfig,
    BetaManagedAgentsGrepToolConfigParams,
    BetaManagedAgentsMCPServerURLDefinition,
    BetaManagedAgentsMCPToolConfig,
    BetaManagedAgentsMCPToolConfigParams,
    BetaManagedAgentsMCPToolset,
    BetaManagedAgentsMCPToolsetDefaultConfig,
    BetaManagedAgentsMCPToolsetDefaultConfigParams,
    BetaManagedAgentsMCPToolsetParams,
    BetaManagedAgentsModel,
    BetaManagedAgentsModelParam,
    BetaManagedAgentsModelConfig,
    BetaManagedAgentsModelConfigParams,
    BetaManagedAgentsMultiagentAdvisor,
    BetaManagedAgentsMultiagentAdvisorDisabled,
    BetaManagedAgentsMultiagentAdvisorDisabledParams,
    BetaManagedAgentsMultiagentAdvisorEnabled,
    BetaManagedAgentsMultiagentAdvisorEnabledParams,
    BetaManagedAgentsMultiagentAdvisorParams,
    BetaManagedAgentsMultiagentCoordinator,
    BetaManagedAgentsMultiagentCoordinatorParams,
    BetaManagedAgentsMultiagentInlineAgents,
    BetaManagedAgentsMultiagentInlineAgentsDisabled,
    BetaManagedAgentsMultiagentInlineAgentsDisabledParams,
    BetaManagedAgentsMultiagentInlineAgentsEnabled,
    BetaManagedAgentsMultiagentInlineAgentsEnabledParams,
    BetaManagedAgentsMultiagentInlineAgentsParams,
    BetaManagedAgentsMultiagentPredefinedAgentParams,
    BetaManagedAgentsMultiagentSelfParams,
    BetaManagedAgentsMultiagentSubagents,
    BetaManagedAgentsMultiagentSubagentsDisabled,
    BetaManagedAgentsMultiagentSubagentsDisabledParams,
    BetaManagedAgentsMultiagentSubagentsEnabled,
    BetaManagedAgentsMultiagentSubagentsEnabledParams,
    BetaManagedAgentsMultiagentSubagentsParams,
    BetaManagedAgentsMultiagentWorkflows,
    BetaManagedAgentsMultiagentWorkflowsDisabled,
    BetaManagedAgentsMultiagentWorkflowsDisabledParams,
    BetaManagedAgentsMultiagentWorkflowsEnabled,
    BetaManagedAgentsMultiagentWorkflowsEnabledParams,
    BetaManagedAgentsMultiagentWorkflowsParams,
    BetaManagedAgentsMultiagent20261001,
    BetaManagedAgentsMultiagent20261001Params,
    BetaManagedAgentsReadToolConfig,
    BetaManagedAgentsReadToolConfigParams,
    BetaManagedAgentsServiceAccountExecutionIdentity,
    BetaManagedAgentsServiceAccountExecutionIdentityParams,
    BetaManagedAgentsSessionThreadAgent,
    BetaManagedAgentsSkillParams,
    BetaManagedAgentsURLMCPServerParams,
    BetaManagedAgentsUserLocation,
    BetaManagedAgentsUserLocationParam,
    BetaManagedAgentsWebFetchToolConfig,
    BetaManagedAgentsWebFetchToolConfigParams,
    BetaManagedAgentsWebFetchURLSourceAll,
    BetaManagedAgentsWebFetchURLSourceAllParam,
    BetaManagedAgentsWebFetchURLSourceExcept,
    BetaManagedAgentsWebFetchURLSourceExceptParam,
    BetaManagedAgentsWebFetchURLSourceNone,
    BetaManagedAgentsWebFetchURLSourceNoneParam,
    BetaManagedAgentsWebFetchURLSourceOnly,
    BetaManagedAgentsWebFetchURLSourceOnlyParam,
    BetaManagedAgentsWebFetchURLSourceShorthand,
    BetaManagedAgentsWebFetchURLSourceToolFilter,
    BetaManagedAgentsWebFetchURLSourceToolFilterParam,
    BetaManagedAgentsWebFetchURLSourceToolFilterParams,
    BetaManagedAgentsWebFetchURLSourceToolReference,
    BetaManagedAgentsWebFetchURLSourceToolReferenceParam,
    BetaManagedAgentsWebFetchURLSourceUserInput,
    BetaManagedAgentsWebFetchURLSourceUserInputParam,
    BetaManagedAgentsWebFetchURLSourceUserInputParams,
    BetaManagedAgentsWebFetchURLSources,
    BetaManagedAgentsWebFetchURLSourcesParams,
    BetaManagedAgentsWebSearchToolConfig,
    BetaManagedAgentsWebSearchToolConfigParams,
    BetaManagedAgentsWriteToolConfig,
    BetaManagedAgentsWriteToolConfigParams,
)
```

Methods:

- <code title="post /v1/agents">client.beta.agents.<a href="./src/anthropic/resources/beta/agents/agents.py">create</a>(\*\*<a href="src/anthropic/types/beta/agent_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_managed_agents_agent.py">BetaManagedAgentsAgent</a></code>
- <code title="get /v1/agents/{agent_id}">client.beta.agents.<a href="./src/anthropic/resources/beta/agents/agents.py">retrieve</a>(agent_id, \*\*<a href="src/anthropic/types/beta/agent_retrieve_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_managed_agents_agent.py">BetaManagedAgentsAgent</a></code>
- <code title="post /v1/agents/{agent_id}">client.beta.agents.<a href="./src/anthropic/resources/beta/agents/agents.py">update</a>(agent_id, \*\*<a href="src/anthropic/types/beta/agent_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_managed_agents_agent.py">BetaManagedAgentsAgent</a></code>
- <code title="get /v1/agents">client.beta.agents.<a href="./src/anthropic/resources/beta/agents/agents.py">list</a>(\*\*<a href="src/anthropic/types/beta/agent_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_managed_agents_agent.py">SyncPageCursor[BetaManagedAgentsAgent]</a></code>
- <code title="post /v1/agents/{agent_id}/archive">client.beta.agents.<a href="./src/anthropic/resources/beta/agents/agents.py">archive</a>(agent_id) -> <a href="./src/anthropic/types/beta/beta_managed_agents_agent.py">BetaManagedAgentsAgent</a></code>

### Versions

Methods:

- <code title="get /v1/agents/{agent_id}/versions">client.beta.agents.versions.<a href="./src/anthropic/resources/beta/agents/versions.py">list</a>(agent_id, \*\*<a href="src/anthropic/types/beta/agents/version_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_managed_agents_agent.py">SyncPageCursor[BetaManagedAgentsAgent]</a></code>

## Environments

Types:

```python
from anthropic.types.beta import (
    BetaCloudConfig,
    BetaCloudConfigParams,
    BetaEnvironment,
    BetaEnvironmentArchivedErrorDetails,
    BetaEnvironmentCreateDisabledErrorDetails,
    BetaEnvironmentDeleteResponse,
    BetaEnvironmentNotFoundErrorDetails,
    BetaEnvironmentUpdateDisabledErrorDetails,
    BetaInvalidConfigTypeChangeErrorDetails,
    BetaInvalidMetadataErrorDetails,
    BetaLimitedNetwork,
    BetaLimitedNetworkParams,
    BetaPackages,
    BetaPackagesParams,
    BetaSelfHostedConfig,
    BetaSelfHostedConfigParams,
    BetaUnrestrictedNetwork,
    BetaUnrestrictedNetworkParam,
    BetaEnvironmentArchivedError,
    BetaInvalidConfigTypeChangeError,
    BetaInvalidMetadataError,
    BetaEnvironmentCreateDisabledError,
    BetaEnvironmentUpdateDisabledError,
    BetaEnvironmentNotFoundError,
)
```

Methods:

- <code title="post /v1/environments">client.beta.environments.<a href="./src/anthropic/resources/beta/environments/environments.py">create</a>(\*\*<a href="src/anthropic/types/beta/environment_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_environment.py">BetaEnvironment</a></code>
- <code title="get /v1/environments/{environment_id}">client.beta.environments.<a href="./src/anthropic/resources/beta/environments/environments.py">retrieve</a>(environment_id) -> <a href="./src/anthropic/types/beta/beta_environment.py">BetaEnvironment</a></code>
- <code title="post /v1/environments/{environment_id}">client.beta.environments.<a href="./src/anthropic/resources/beta/environments/environments.py">update</a>(environment_id, \*\*<a href="src/anthropic/types/beta/environment_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_environment.py">BetaEnvironment</a></code>
- <code title="get /v1/environments">client.beta.environments.<a href="./src/anthropic/resources/beta/environments/environments.py">list</a>(\*\*<a href="src/anthropic/types/beta/environment_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_environment.py">SyncPageCursor[BetaEnvironment]</a></code>
- <code title="delete /v1/environments/{environment_id}">client.beta.environments.<a href="./src/anthropic/resources/beta/environments/environments.py">delete</a>(environment_id) -> <a href="./src/anthropic/types/beta/beta_environment_delete_response.py">BetaEnvironmentDeleteResponse</a></code>
- <code title="post /v1/environments/{environment_id}/archive">client.beta.environments.<a href="./src/anthropic/resources/beta/environments/environments.py">archive</a>(environment_id) -> <a href="./src/anthropic/types/beta/beta_environment.py">BetaEnvironment</a></code>

### Work

Types:

```python
from anthropic.types.beta.environments import (
    BetaHeartbeatPreconditionFailedErrorDetails,
    BetaSelfHostedWork,
    BetaSelfHostedWorkHeartbeatResponse,
    BetaSelfHostedWorkListResponse,
    BetaSelfHostedWorkQueueStats,
    BetaSessionWorkData,
    BetaWorkLeaseState,
    BetaHeartbeatPreconditionFailedError,
)
```

Methods:

- <code title="get /v1/environments/{environment_id}/work/{work_id}">client.beta.environments.work.<a href="./src/anthropic/resources/beta/environments/work.py">retrieve</a>(work_id, \*, environment_id) -> <a href="./src/anthropic/types/beta/environments/beta_self_hosted_work.py">BetaSelfHostedWork</a></code>
- <code title="post /v1/environments/{environment_id}/work/{work_id}">client.beta.environments.work.<a href="./src/anthropic/resources/beta/environments/work.py">update</a>(work_id, \*, environment_id, \*\*<a href="src/anthropic/types/beta/environments/work_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/environments/beta_self_hosted_work.py">BetaSelfHostedWork</a></code>
- <code title="get /v1/environments/{environment_id}/work">client.beta.environments.work.<a href="./src/anthropic/resources/beta/environments/work.py">list</a>(environment_id, \*\*<a href="src/anthropic/types/beta/environments/work_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/environments/beta_self_hosted_work.py">SyncPageCursor[BetaSelfHostedWork]</a></code>
- <code title="post /v1/environments/{environment_id}/work/{work_id}/ack">client.beta.environments.work.<a href="./src/anthropic/resources/beta/environments/work.py">ack</a>(work_id, \*, environment_id) -> <a href="./src/anthropic/types/beta/environments/beta_self_hosted_work.py">BetaSelfHostedWork</a></code>
- <code title="post /v1/environments/{environment_id}/work/{work_id}/heartbeat">client.beta.environments.work.<a href="./src/anthropic/resources/beta/environments/work.py">heartbeat</a>(work_id, \*, environment_id, \*\*<a href="src/anthropic/types/beta/environments/work_heartbeat_params.py">params</a>) -> <a href="./src/anthropic/types/beta/environments/beta_self_hosted_work_heartbeat_response.py">BetaSelfHostedWorkHeartbeatResponse</a></code>
- <code title="get /v1/environments/{environment_id}/work/poll">client.beta.environments.work.<a href="./src/anthropic/resources/beta/environments/work.py">poll</a>(environment_id, \*\*<a href="src/anthropic/types/beta/environments/work_poll_params.py">params</a>) -> <a href="./src/anthropic/types/beta/environments/beta_self_hosted_work.py">Optional[BetaSelfHostedWork]</a></code>
- <code title="get /v1/environments/{environment_id}/work/stats">client.beta.environments.work.<a href="./src/anthropic/resources/beta/environments/work.py">stats</a>(environment_id) -> <a href="./src/anthropic/types/beta/environments/beta_self_hosted_work_queue_stats.py">BetaSelfHostedWorkQueueStats</a></code>
- <code title="post /v1/environments/{environment_id}/work/{work_id}/stop">client.beta.environments.work.<a href="./src/anthropic/resources/beta/environments/work.py">stop</a>(work_id, \*, environment_id, \*\*<a href="src/anthropic/types/beta/environments/work_stop_params.py">params</a>) -> <a href="./src/anthropic/types/beta/environments/beta_self_hosted_work.py">BetaSelfHostedWork</a></code>

## Sessions

Types:

```python
from anthropic.types.beta import (
    BetaManagedAgentsAdvisorParams,
    BetaManagedAgentsAgentMessagePreview,
    BetaManagedAgentsAgentParams,
    BetaManagedAgentsAgentThinkingPreview,
    BetaManagedAgentsAgentWithOverridesParams,
    BetaManagedAgentsBranchCheckout,
    BetaManagedAgentsBranchCheckoutParam,
    BetaManagedAgentsBudgetLimit,
    BetaManagedAgentsBudgetLimitParam,
    BetaManagedAgentsCacheCreationUsage,
    BetaManagedAgentsCommitCheckout,
    BetaManagedAgentsCommitCheckoutParam,
    BetaManagedAgentsDeletedSession,
    BetaManagedAgentsDeltaContent,
    BetaManagedAgentsDeltaEvent,
    BetaManagedAgentsDeltaType,
    BetaManagedAgentsFileResourceParams,
    BetaManagedAgentsGitHubRepositoryResourceParams,
    BetaManagedAgentsMemoryStoreResourceParam,
    BetaManagedAgentsMultiagent,
    BetaManagedAgentsMultiagentParams,
    BetaManagedAgentsMultiagentRosterEntryParams,
    BetaManagedAgentsOutcomeEvaluationResource,
    BetaManagedAgentsServerToolUsage,
    BetaManagedAgentsSession,
    BetaManagedAgentsSessionAgent,
    BetaManagedAgentsSessionAgentUpdateParam,
    BetaManagedAgentsSessionAsyncTools,
    BetaManagedAgentsSessionAsyncToolsDisabled,
    BetaManagedAgentsSessionAsyncToolsDisabledParams,
    BetaManagedAgentsSessionAsyncToolsEnabled,
    BetaManagedAgentsSessionAsyncToolsEnabledParams,
    BetaManagedAgentsSessionAsyncToolsParams,
    BetaManagedAgentsSessionMultiagent,
    BetaManagedAgentsSessionMultiagentCoordinator,
    BetaManagedAgentsSessionMultiagentSubagents,
    BetaManagedAgentsSessionMultiagentSubagentsEnabled,
    BetaManagedAgentsSessionMultiagentWorkflows,
    BetaManagedAgentsSessionMultiagentWorkflowsEnabled,
    BetaManagedAgentsSessionMultiagent20261001,
    BetaManagedAgentsSessionStats,
    BetaManagedAgentsSessionUpdatedEvent,
    BetaManagedAgentsSessionUsage,
    BetaManagedAgentsSessionUsageEvent,
    BetaManagedAgentsStartEvent,
    BetaManagedAgentsStartEventPreview,
    BetaManagedAgentsSystemContentBlock,
    BetaManagedAgentsSystemContentBlockParam,
    BetaManagedAgentsSystemMessageEvent,
    BetaManagedAgentsUserToolResultEvent,
)
```

Methods:

- <code title="post /v1/sessions">client.beta.sessions.<a href="./src/anthropic/resources/beta/sessions/sessions.py">create</a>(\*\*<a href="src/anthropic/types/beta/session_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_managed_agents_session.py">BetaManagedAgentsSession</a></code>
- <code title="get /v1/sessions/{session_id}">client.beta.sessions.<a href="./src/anthropic/resources/beta/sessions/sessions.py">retrieve</a>(session_id) -> <a href="./src/anthropic/types/beta/beta_managed_agents_session.py">BetaManagedAgentsSession</a></code>
- <code title="post /v1/sessions/{session_id}">client.beta.sessions.<a href="./src/anthropic/resources/beta/sessions/sessions.py">update</a>(session_id, \*\*<a href="src/anthropic/types/beta/session_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_managed_agents_session.py">BetaManagedAgentsSession</a></code>
- <code title="get /v1/sessions">client.beta.sessions.<a href="./src/anthropic/resources/beta/sessions/sessions.py">list</a>(\*\*<a href="src/anthropic/types/beta/session_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_managed_agents_session.py">SyncBidirectionalPageCursor[BetaManagedAgentsSession]</a></code>
- <code title="delete /v1/sessions/{session_id}">client.beta.sessions.<a href="./src/anthropic/resources/beta/sessions/sessions.py">delete</a>(session_id) -> <a href="./src/anthropic/types/beta/beta_managed_agents_deleted_session.py">BetaManagedAgentsDeletedSession</a></code>
- <code title="post /v1/sessions/{session_id}/archive">client.beta.sessions.<a href="./src/anthropic/resources/beta/sessions/sessions.py">archive</a>(session_id) -> <a href="./src/anthropic/types/beta/beta_managed_agents_session.py">BetaManagedAgentsSession</a></code>

### Events

Types:

```python
from anthropic.types.beta.sessions import (
    BetaManagedAgentsAgentAutoEvaluatedPermission,
    BetaManagedAgentsAgentAutoEvaluatedPermissionAllow,
    BetaManagedAgentsAgentAutoEvaluatedPermissionAsk,
    BetaManagedAgentsAgentAutoEvaluatedPermissionDeny,
    BetaManagedAgentsAgentCustomToolUseEvent,
    BetaManagedAgentsAgentEvaluatedPermission,
    BetaManagedAgentsAgentMCPToolResultEvent,
    BetaManagedAgentsAgentMCPToolUseEvent,
    BetaManagedAgentsAgentMessageEvent,
    BetaManagedAgentsAgentThinkingEvent,
    BetaManagedAgentsAgentThreadContextCompactedEvent,
    BetaManagedAgentsAgentThreadMessageReceivedEvent,
    BetaManagedAgentsAgentThreadMessageSentEvent,
    BetaManagedAgentsAgentToolEvaluation,
    BetaManagedAgentsAgentToolEvaluationAlwaysAllow,
    BetaManagedAgentsAgentToolEvaluationAlwaysAsk,
    BetaManagedAgentsAgentToolEvaluationAuto,
    BetaManagedAgentsAgentToolResultEvent,
    BetaManagedAgentsAgentToolUseEvent,
    BetaManagedAgentsBase64DocumentSource,
    BetaManagedAgentsBase64DocumentSourceParam,
    BetaManagedAgentsBase64ImageSource,
    BetaManagedAgentsBase64ImageSourceParam,
    BetaManagedAgentsBillingErrorObject,
    BetaManagedAgentsCompactionLimitReachedErrorObject,
    BetaManagedAgentsCredentialHostUnreachableErrorObject,
    BetaManagedAgentsDocumentBlock,
    BetaManagedAgentsDocumentBlockParam,
    BetaManagedAgentsEventParams,
    BetaManagedAgentsFileDocumentSource,
    BetaManagedAgentsFileDocumentSourceParam,
    BetaManagedAgentsFileImageSource,
    BetaManagedAgentsFileImageSourceParam,
    BetaManagedAgentsFileNotFoundErrorObject,
    BetaManagedAgentsFileRubric,
    BetaManagedAgentsFileRubricParams,
    BetaManagedAgentsImageBlock,
    BetaManagedAgentsImageBlockParam,
    BetaManagedAgentsImageDimensionsTooLargeErrorObject,
    BetaManagedAgentsMaxWorkflowRunsWorkflowRunErrorObject,
    BetaManagedAgentsMCPAuthenticationFailedErrorObject,
    BetaManagedAgentsMCPConnectionFailedErrorObject,
    BetaManagedAgentsMediaDownloadFailedErrorObject,
    BetaManagedAgentsMediaProcessingFailedErrorObject,
    BetaManagedAgentsMediaRejectedErrorObject,
    BetaManagedAgentsModelOverloadedErrorObject,
    BetaManagedAgentsModelRateLimitedErrorObject,
    BetaManagedAgentsModelRequestFailedErrorObject,
    BetaManagedAgentsPlainTextDocumentSource,
    BetaManagedAgentsPlainTextDocumentSourceParam,
    BetaManagedAgentsProgramWorkflowRunErrorObject,
    BetaManagedAgentsRedactedBlock,
    BetaManagedAgentsRedactedBlockParam,
    BetaManagedAgentsRepositoryAuthenticationErrorObject,
    BetaManagedAgentsRepositoryCheckoutErrorObject,
    BetaManagedAgentsRepositoryCloneErrorObject,
    BetaManagedAgentsRepositoryForbiddenErrorObject,
    BetaManagedAgentsRepositoryNotFoundErrorObject,
    BetaManagedAgentsRetryStatusExhausted,
    BetaManagedAgentsRetryStatusRetrying,
    BetaManagedAgentsRetryStatusTerminal,
    BetaManagedAgentsSearchResultBlock,
    BetaManagedAgentsSearchResultBlockParam,
    BetaManagedAgentsSearchResultCitations,
    BetaManagedAgentsSearchResultCitationsParam,
    BetaManagedAgentsSearchResultContent,
    BetaManagedAgentsSearchResultContentParam,
    BetaManagedAgentsSendSessionEvents,
    BetaManagedAgentsSessionBudgetReached,
    BetaManagedAgentsSessionDeletedEvent,
    BetaManagedAgentsSessionEndTurn,
    BetaManagedAgentsSessionErrorEvent,
    BetaManagedAgentsSessionEvent,
    BetaManagedAgentsSessionEventType,
    BetaManagedAgentsSessionRefusal,
    BetaManagedAgentsSessionRefusalStopDetails,
    BetaManagedAgentsSessionRequiresAction,
    BetaManagedAgentsSessionRetriesExhausted,
    BetaManagedAgentsSessionStatusIdleEvent,
    BetaManagedAgentsSessionStatusRescheduledEvent,
    BetaManagedAgentsSessionStatusRunningEvent,
    BetaManagedAgentsSessionStatusTerminatedEvent,
    BetaManagedAgentsSessionThreadCreatedEvent,
    BetaManagedAgentsSessionThreadStatusIdleEvent,
    BetaManagedAgentsSessionThreadStatusRescheduledEvent,
    BetaManagedAgentsSessionThreadStatusRunningEvent,
    BetaManagedAgentsSessionThreadStatusTerminatedEvent,
    BetaManagedAgentsSessionUsageSnapshot,
    BetaManagedAgentsSpanModelRequestEndEvent,
    BetaManagedAgentsSpanModelRequestStartEvent,
    BetaManagedAgentsSpanModelUsage,
    BetaManagedAgentsSpanOutcomeEvaluationEndEvent,
    BetaManagedAgentsSpanOutcomeEvaluationOngoingEvent,
    BetaManagedAgentsSpanOutcomeEvaluationStartEvent,
    BetaManagedAgentsStreamSessionEvents,
    BetaManagedAgentsSystemMessageEventParams,
    BetaManagedAgentsTextBlock,
    BetaManagedAgentsTextBlockParam,
    BetaManagedAgentsTextRubric,
    BetaManagedAgentsTextRubricParams,
    BetaManagedAgentsThreadLimitWorkflowRunErrorObject,
    BetaManagedAgentsTimeoutWorkflowRunErrorObject,
    BetaManagedAgentsToolUseLimitReachedErrorObject,
    BetaManagedAgentsUnknownErrorObject,
    BetaManagedAgentsUnknownWorkflowRunErrorObject,
    BetaManagedAgentsURLDocumentSource,
    BetaManagedAgentsURLDocumentSourceParam,
    BetaManagedAgentsURLImageSource,
    BetaManagedAgentsURLImageSourceParam,
    BetaManagedAgentsUserCustomToolResultEvent,
    BetaManagedAgentsUserCustomToolResultEventParams,
    BetaManagedAgentsUserDefineOutcomeEvent,
    BetaManagedAgentsUserDefineOutcomeEventParams,
    BetaManagedAgentsUserInterruptEvent,
    BetaManagedAgentsUserInterruptEventParams,
    BetaManagedAgentsUserMessageEvent,
    BetaManagedAgentsUserMessageEventParams,
    BetaManagedAgentsUserToolConfirmationEvent,
    BetaManagedAgentsUserToolConfirmationEventParams,
    BetaManagedAgentsUserToolResultEventParams,
    BetaManagedAgentsWorkflowRunCreatedEvent,
    BetaManagedAgentsWorkflowRunErrorEvent,
    BetaManagedAgentsWorkflowRunErrorObject,
    BetaManagedAgentsWorkflowRunPhase,
    BetaManagedAgentsWorkflowRunPhaseEndedEvent,
    BetaManagedAgentsWorkflowRunPhaseStartedEvent,
    BetaManagedAgentsWorkflowRunResult,
    BetaManagedAgentsWorkflowRunResultCompleted,
    BetaManagedAgentsWorkflowRunResultErrorObject,
    BetaManagedAgentsWorkflowRunResultStopped,
    BetaManagedAgentsWorkflowRunStatusEndedEvent,
    BetaManagedAgentsWorkflowRunStatusIdleEvent,
    BetaManagedAgentsWorkflowRunStatusRunningEvent,
    BetaManagedAgentsUnknownError,
    BetaManagedAgentsModelOverloadedError,
    BetaManagedAgentsModelRateLimitedError,
    BetaManagedAgentsModelRequestFailedError,
    BetaManagedAgentsMCPConnectionFailedError,
    BetaManagedAgentsMCPAuthenticationFailedError,
    BetaManagedAgentsBillingError,
    BetaManagedAgentsToolUseLimitReachedError,
    BetaManagedAgentsCompactionLimitReachedError,
    BetaManagedAgentsCredentialHostUnreachableError,
    BetaManagedAgentsRepositoryAuthenticationError,
    BetaManagedAgentsRepositoryForbiddenError,
    BetaManagedAgentsRepositoryNotFoundError,
    BetaManagedAgentsRepositoryCheckoutError,
    BetaManagedAgentsRepositoryCloneError,
    BetaManagedAgentsWorkflowRunResultError,
    BetaManagedAgentsWorkflowRunError,
    BetaManagedAgentsTimeoutWorkflowRunError,
    BetaManagedAgentsProgramWorkflowRunError,
    BetaManagedAgentsUnknownWorkflowRunError,
    BetaManagedAgentsThreadLimitWorkflowRunError,
    BetaManagedAgentsMaxWorkflowRunsWorkflowRunError,
)
```

Methods:

- <code title="get /v1/sessions/{session_id}/events">client.beta.sessions.events.<a href="./src/anthropic/resources/beta/sessions/events.py">list</a>(session_id, \*\*<a href="src/anthropic/types/beta/sessions/event_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/sessions/beta_managed_agents_session_event.py">SyncPageCursor[BetaManagedAgentsSessionEvent]</a></code>
- <code title="post /v1/sessions/{session_id}/events">client.beta.sessions.events.<a href="./src/anthropic/resources/beta/sessions/events.py">send</a>(session_id, \*\*<a href="src/anthropic/types/beta/sessions/event_send_params.py">params</a>) -> <a href="./src/anthropic/types/beta/sessions/beta_managed_agents_send_session_events.py">BetaManagedAgentsSendSessionEvents</a></code>
- <code title="get /v1/sessions/{session_id}/events/stream">client.beta.sessions.events.<a href="./src/anthropic/resources/beta/sessions/events.py">stream</a>(session_id, \*\*<a href="src/anthropic/types/beta/sessions/event_stream_params.py">params</a>) -> <a href="./src/anthropic/types/beta/sessions/beta_managed_agents_stream_session_events.py">BetaManagedAgentsStreamSessionEvents</a></code>

### Resources

Types:

```python
from anthropic.types.beta.sessions import (
    BetaManagedAgentsDeleteSessionResource,
    BetaManagedAgentsFileResource,
    BetaManagedAgentsGitHubRepositoryResource,
    BetaManagedAgentsMemoryStoreResource,
    BetaManagedAgentsSessionResource,
    ResourceRetrieveResponse,
    ResourceUpdateResponse,
)
```

Methods:

- <code title="get /v1/sessions/{session_id}/resources/{resource_id}">client.beta.sessions.resources.<a href="./src/anthropic/resources/beta/sessions/resources.py">retrieve</a>(resource_id, \*, session_id) -> <a href="./src/anthropic/types/beta/sessions/resource_retrieve_response.py">ResourceRetrieveResponse</a></code>
- <code title="post /v1/sessions/{session_id}/resources/{resource_id}">client.beta.sessions.resources.<a href="./src/anthropic/resources/beta/sessions/resources.py">update</a>(resource_id, \*, session_id, \*\*<a href="src/anthropic/types/beta/sessions/resource_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/sessions/resource_update_response.py">ResourceUpdateResponse</a></code>
- <code title="get /v1/sessions/{session_id}/resources">client.beta.sessions.resources.<a href="./src/anthropic/resources/beta/sessions/resources.py">list</a>(session_id, \*\*<a href="src/anthropic/types/beta/sessions/resource_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/sessions/beta_managed_agents_session_resource.py">SyncPageCursor[BetaManagedAgentsSessionResource]</a></code>
- <code title="delete /v1/sessions/{session_id}/resources/{resource_id}">client.beta.sessions.resources.<a href="./src/anthropic/resources/beta/sessions/resources.py">delete</a>(resource_id, \*, session_id) -> <a href="./src/anthropic/types/beta/sessions/beta_managed_agents_delete_session_resource.py">BetaManagedAgentsDeleteSessionResource</a></code>
- <code title="post /v1/sessions/{session_id}/resources">client.beta.sessions.resources.<a href="./src/anthropic/resources/beta/sessions/resources.py">add</a>(session_id, \*\*<a href="src/anthropic/types/beta/sessions/resource_add_params.py">params</a>) -> <a href="./src/anthropic/types/beta/sessions/beta_managed_agents_file_resource.py">BetaManagedAgentsFileResource</a></code>

### Threads

Types:

```python
from anthropic.types.beta.sessions import (
    BetaManagedAgentsInlineAgent,
    BetaManagedAgentsSessionThread,
    BetaManagedAgentsSessionThreadStats,
    BetaManagedAgentsSessionThreadStatus,
    BetaManagedAgentsSessionThreadUsage,
    BetaManagedAgentsStreamSessionThreadEvents,
)
```

Methods:

- <code title="get /v1/sessions/{session_id}/threads/{thread_id}">client.beta.sessions.threads.<a href="./src/anthropic/resources/beta/sessions/threads/threads.py">retrieve</a>(thread_id, \*, session_id) -> <a href="./src/anthropic/types/beta/sessions/beta_managed_agents_session_thread.py">BetaManagedAgentsSessionThread</a></code>
- <code title="get /v1/sessions/{session_id}/threads">client.beta.sessions.threads.<a href="./src/anthropic/resources/beta/sessions/threads/threads.py">list</a>(session_id, \*\*<a href="src/anthropic/types/beta/sessions/thread_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/sessions/beta_managed_agents_session_thread.py">SyncPageCursor[BetaManagedAgentsSessionThread]</a></code>
- <code title="post /v1/sessions/{session_id}/threads/{thread_id}/archive">client.beta.sessions.threads.<a href="./src/anthropic/resources/beta/sessions/threads/threads.py">archive</a>(thread_id, \*, session_id) -> <a href="./src/anthropic/types/beta/sessions/beta_managed_agents_session_thread.py">BetaManagedAgentsSessionThread</a></code>

#### Events

Methods:

- <code title="get /v1/sessions/{session_id}/threads/{thread_id}/events">client.beta.sessions.threads.events.<a href="./src/anthropic/resources/beta/sessions/threads/events.py">list</a>(thread_id, \*, session_id, \*\*<a href="src/anthropic/types/beta/sessions/threads/event_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/sessions/beta_managed_agents_session_event.py">SyncPageCursor[BetaManagedAgentsSessionEvent]</a></code>
- <code title="get /v1/sessions/{session_id}/threads/{thread_id}/stream">client.beta.sessions.threads.events.<a href="./src/anthropic/resources/beta/sessions/threads/events.py">stream</a>(thread_id, \*, session_id, \*\*<a href="src/anthropic/types/beta/sessions/threads/event_stream_params.py">params</a>) -> <a href="./src/anthropic/types/beta/sessions/beta_managed_agents_stream_session_thread_events.py">BetaManagedAgentsStreamSessionThreadEvents</a></code>

## Deployments

Types:

```python
from anthropic.types.beta import (
    BetaManagedAgentsAgentArchivedDeploymentPausedReasonErrorObject,
    BetaManagedAgentsDeployment,
    BetaManagedAgentsDeploymentInitialEvent,
    BetaManagedAgentsDeploymentInitialEventParams,
    BetaManagedAgentsDeploymentPausedReason,
    BetaManagedAgentsDeploymentPausedReasonErrorObject,
    BetaManagedAgentsDeploymentStatus,
    BetaManagedAgentsDeploymentSystemMessageEvent,
    BetaManagedAgentsDeploymentUserDefineOutcomeEvent,
    BetaManagedAgentsDeploymentUserMessageEvent,
    BetaManagedAgentsEnvironmentArchivedDeploymentPausedReasonErrorObject,
    BetaManagedAgentsEnvironmentNotFoundDeploymentPausedReasonErrorObject,
    BetaManagedAgentsErrorDeploymentPausedReason,
    BetaManagedAgentsFileNotFoundDeploymentPausedReasonErrorObject,
    BetaManagedAgentsFileResourceConfig,
    BetaManagedAgentsGitHubRepositoryResourceConfig,
    BetaManagedAgentsManualDeploymentPausedReason,
    BetaManagedAgentsMCPEgressBlockedDeploymentPausedReasonErrorObject,
    BetaManagedAgentsMemoryStoreArchivedDeploymentPausedReasonErrorObject,
    BetaManagedAgentsMemoryStoreResourceConfig,
    BetaManagedAgentsOrganizationDisabledDeploymentPausedReasonErrorObject,
    BetaManagedAgentsSchedule,
    BetaManagedAgentsScheduleParams,
    BetaManagedAgentsSelfHostedResourcesUnsupportedDeploymentPausedReasonErrorObject,
    BetaManagedAgentsSessionResourceConfig,
    BetaManagedAgentsSessionResourceNotFoundDeploymentPausedReasonErrorObject,
    BetaManagedAgentsSkillNotFoundDeploymentPausedReasonErrorObject,
    BetaManagedAgentsUnknownDeploymentPausedReasonErrorObject,
    BetaManagedAgentsVaultArchivedDeploymentPausedReasonErrorObject,
    BetaManagedAgentsVaultNotFoundDeploymentPausedReasonErrorObject,
    BetaManagedAgentsWorkspaceArchivedDeploymentPausedReasonErrorObject,
    BetaManagedAgentsEnvironmentArchivedDeploymentPausedReasonError,
    BetaManagedAgentsAgentArchivedDeploymentPausedReasonError,
    BetaManagedAgentsEnvironmentNotFoundDeploymentPausedReasonError,
    BetaManagedAgentsSelfHostedResourcesUnsupportedDeploymentPausedReasonError,
    BetaManagedAgentsMCPEgressBlockedDeploymentPausedReasonError,
    BetaManagedAgentsVaultNotFoundDeploymentPausedReasonError,
    BetaManagedAgentsFileNotFoundDeploymentPausedReasonError,
    BetaManagedAgentsSessionResourceNotFoundDeploymentPausedReasonError,
    BetaManagedAgentsWorkspaceArchivedDeploymentPausedReasonError,
    BetaManagedAgentsOrganizationDisabledDeploymentPausedReasonError,
    BetaManagedAgentsMemoryStoreArchivedDeploymentPausedReasonError,
    BetaManagedAgentsSkillNotFoundDeploymentPausedReasonError,
    BetaManagedAgentsVaultArchivedDeploymentPausedReasonError,
    BetaManagedAgentsUnknownDeploymentPausedReasonError,
    BetaManagedAgentsDeploymentPausedReasonError,
)
```

Methods:

- <code title="post /v1/deployments">client.beta.deployments.<a href="./src/anthropic/resources/beta/deployments.py">create</a>(\*\*<a href="src/anthropic/types/beta/deployment_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_managed_agents_deployment.py">BetaManagedAgentsDeployment</a></code>
- <code title="get /v1/deployments/{deployment_id}">client.beta.deployments.<a href="./src/anthropic/resources/beta/deployments.py">retrieve</a>(deployment_id) -> <a href="./src/anthropic/types/beta/beta_managed_agents_deployment.py">BetaManagedAgentsDeployment</a></code>
- <code title="post /v1/deployments/{deployment_id}">client.beta.deployments.<a href="./src/anthropic/resources/beta/deployments.py">update</a>(deployment_id, \*\*<a href="src/anthropic/types/beta/deployment_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_managed_agents_deployment.py">BetaManagedAgentsDeployment</a></code>
- <code title="get /v1/deployments">client.beta.deployments.<a href="./src/anthropic/resources/beta/deployments.py">list</a>(\*\*<a href="src/anthropic/types/beta/deployment_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_managed_agents_deployment.py">SyncPageCursor[BetaManagedAgentsDeployment]</a></code>
- <code title="post /v1/deployments/{deployment_id}/archive">client.beta.deployments.<a href="./src/anthropic/resources/beta/deployments.py">archive</a>(deployment_id) -> <a href="./src/anthropic/types/beta/beta_managed_agents_deployment.py">BetaManagedAgentsDeployment</a></code>
- <code title="post /v1/deployments/{deployment_id}/pause">client.beta.deployments.<a href="./src/anthropic/resources/beta/deployments.py">pause</a>(deployment_id) -> <a href="./src/anthropic/types/beta/beta_managed_agents_deployment.py">BetaManagedAgentsDeployment</a></code>
- <code title="post /v1/deployments/{deployment_id}/run">client.beta.deployments.<a href="./src/anthropic/resources/beta/deployments.py">run</a>(deployment_id) -> <a href="./src/anthropic/types/beta/beta_managed_agents_deployment_run.py">BetaManagedAgentsDeploymentRun</a></code>
- <code title="post /v1/deployments/{deployment_id}/unpause">client.beta.deployments.<a href="./src/anthropic/resources/beta/deployments.py">unpause</a>(deployment_id) -> <a href="./src/anthropic/types/beta/beta_managed_agents_deployment.py">BetaManagedAgentsDeployment</a></code>

## DeploymentRuns

Types:

```python
from anthropic.types.beta import (
    BetaManagedAgentsAgentArchivedRunErrorObject,
    BetaManagedAgentsDeploymentRun,
    BetaManagedAgentsEnvironmentArchivedRunErrorObject,
    BetaManagedAgentsEnvironmentNotFoundRunErrorObject,
    BetaManagedAgentsFileNotFoundRunErrorObject,
    BetaManagedAgentsManualTriggerContext,
    BetaManagedAgentsMCPEgressBlockedRunErrorObject,
    BetaManagedAgentsMemoryStoreArchivedRunErrorObject,
    BetaManagedAgentsOrganizationDisabledRunErrorObject,
    BetaManagedAgentsScheduleTriggerContext,
    BetaManagedAgentsSelfHostedResourcesUnsupportedRunErrorObject,
    BetaManagedAgentsSessionCreationRejectedRunErrorObject,
    BetaManagedAgentsSessionRateLimitedRunErrorObject,
    BetaManagedAgentsSessionResourceNotFoundRunErrorObject,
    BetaManagedAgentsSkillNotFoundRunErrorObject,
    BetaManagedAgentsTriggerContext,
    BetaManagedAgentsTriggerType,
    BetaManagedAgentsUnknownRunErrorObject,
    BetaManagedAgentsVaultArchivedRunErrorObject,
    BetaManagedAgentsVaultNotFoundRunErrorObject,
    BetaManagedAgentsWorkspaceArchivedRunErrorObject,
    BetaManagedAgentsEnvironmentArchivedRunError,
    BetaManagedAgentsAgentArchivedRunError,
    BetaManagedAgentsEnvironmentNotFoundRunError,
    BetaManagedAgentsVaultNotFoundRunError,
    BetaManagedAgentsVaultArchivedRunError,
    BetaManagedAgentsFileNotFoundRunError,
    BetaManagedAgentsMemoryStoreArchivedRunError,
    BetaManagedAgentsSkillNotFoundRunError,
    BetaManagedAgentsSessionResourceNotFoundRunError,
    BetaManagedAgentsWorkspaceArchivedRunError,
    BetaManagedAgentsOrganizationDisabledRunError,
    BetaManagedAgentsSessionRateLimitedRunError,
    BetaManagedAgentsSessionCreationRejectedRunError,
    BetaManagedAgentsUnknownRunError,
    BetaManagedAgentsSelfHostedResourcesUnsupportedRunError,
    BetaManagedAgentsMCPEgressBlockedRunError,
)
```

Methods:

- <code title="get /v1/deployment_runs/{deployment_run_id}">client.beta.deployment_runs.<a href="./src/anthropic/resources/beta/deployment_runs.py">retrieve</a>(deployment_run_id) -> <a href="./src/anthropic/types/beta/beta_managed_agents_deployment_run.py">BetaManagedAgentsDeploymentRun</a></code>
- <code title="get /v1/deployment_runs">client.beta.deployment_runs.<a href="./src/anthropic/resources/beta/deployment_runs.py">list</a>(\*\*<a href="src/anthropic/types/beta/deployment_run_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_managed_agents_deployment_run.py">SyncPageCursor[BetaManagedAgentsDeploymentRun]</a></code>

## Vaults

Types:

```python
from anthropic.types.beta import BetaManagedAgentsDeletedVault, BetaManagedAgentsVault
```

Methods:

- <code title="post /v1/vaults">client.beta.vaults.<a href="./src/anthropic/resources/beta/vaults/vaults.py">create</a>(\*\*<a href="src/anthropic/types/beta/vault_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_managed_agents_vault.py">BetaManagedAgentsVault</a></code>
- <code title="get /v1/vaults/{vault_id}">client.beta.vaults.<a href="./src/anthropic/resources/beta/vaults/vaults.py">retrieve</a>(vault_id) -> <a href="./src/anthropic/types/beta/beta_managed_agents_vault.py">BetaManagedAgentsVault</a></code>
- <code title="post /v1/vaults/{vault_id}">client.beta.vaults.<a href="./src/anthropic/resources/beta/vaults/vaults.py">update</a>(vault_id, \*\*<a href="src/anthropic/types/beta/vault_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_managed_agents_vault.py">BetaManagedAgentsVault</a></code>
- <code title="get /v1/vaults">client.beta.vaults.<a href="./src/anthropic/resources/beta/vaults/vaults.py">list</a>(\*\*<a href="src/anthropic/types/beta/vault_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_managed_agents_vault.py">SyncPageCursor[BetaManagedAgentsVault]</a></code>
- <code title="delete /v1/vaults/{vault_id}">client.beta.vaults.<a href="./src/anthropic/resources/beta/vaults/vaults.py">delete</a>(vault_id) -> <a href="./src/anthropic/types/beta/beta_managed_agents_deleted_vault.py">BetaManagedAgentsDeletedVault</a></code>
- <code title="post /v1/vaults/{vault_id}/archive">client.beta.vaults.<a href="./src/anthropic/resources/beta/vaults/vaults.py">archive</a>(vault_id) -> <a href="./src/anthropic/types/beta/beta_managed_agents_vault.py">BetaManagedAgentsVault</a></code>

### Credentials

Types:

```python
from anthropic.types.beta.vaults import (
    BetaManagedAgentsCredential,
    BetaManagedAgentsCredentialNetworkingParams,
    BetaManagedAgentsCredentialValidation,
    BetaManagedAgentsCredentialValidationStatus,
    BetaManagedAgentsDeletedCredential,
    BetaManagedAgentsEnvironmentVariableAuthResponse,
    BetaManagedAgentsEnvironmentVariableCreateParams,
    BetaManagedAgentsEnvironmentVariableUpdateParams,
    BetaManagedAgentsInjectionLocationParams,
    BetaManagedAgentsInjectionLocationResponse,
    BetaManagedAgentsInjectionLocationUpdateParams,
    BetaManagedAgentsLimitedCredentialNetworkingParams,
    BetaManagedAgentsLimitedCredentialNetworkingResponse,
    BetaManagedAgentsMCPOAuthAuthResponse,
    BetaManagedAgentsMCPOAuthCreateParams,
    BetaManagedAgentsMCPOAuthRefreshParams,
    BetaManagedAgentsMCPOAuthRefreshResponse,
    BetaManagedAgentsMCPOAuthRefreshUpdateParams,
    BetaManagedAgentsMCPOAuthUpdateParams,
    BetaManagedAgentsMCPProbe,
    BetaManagedAgentsRefreshHTTPResponse,
    BetaManagedAgentsRefreshObject,
    BetaManagedAgentsStaticBearerAuthResponse,
    BetaManagedAgentsStaticBearerCreateParams,
    BetaManagedAgentsStaticBearerUpdateParams,
    BetaManagedAgentsTokenEndpointAuthBasicParam,
    BetaManagedAgentsTokenEndpointAuthBasicResponse,
    BetaManagedAgentsTokenEndpointAuthBasicUpdateParam,
    BetaManagedAgentsTokenEndpointAuthNoneParam,
    BetaManagedAgentsTokenEndpointAuthNoneResponse,
    BetaManagedAgentsTokenEndpointAuthPostParam,
    BetaManagedAgentsTokenEndpointAuthPostResponse,
    BetaManagedAgentsTokenEndpointAuthPostUpdateParam,
    BetaManagedAgentsUnrestrictedCredentialNetworkingParams,
    BetaManagedAgentsUnrestrictedCredentialNetworkingResponse,
)
```

Methods:

- <code title="post /v1/vaults/{vault_id}/credentials">client.beta.vaults.credentials.<a href="./src/anthropic/resources/beta/vaults/credentials.py">create</a>(vault_id, \*\*<a href="src/anthropic/types/beta/vaults/credential_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/vaults/beta_managed_agents_credential.py">BetaManagedAgentsCredential</a></code>
- <code title="get /v1/vaults/{vault_id}/credentials/{credential_id}">client.beta.vaults.credentials.<a href="./src/anthropic/resources/beta/vaults/credentials.py">retrieve</a>(credential_id, \*, vault_id) -> <a href="./src/anthropic/types/beta/vaults/beta_managed_agents_credential.py">BetaManagedAgentsCredential</a></code>
- <code title="post /v1/vaults/{vault_id}/credentials/{credential_id}">client.beta.vaults.credentials.<a href="./src/anthropic/resources/beta/vaults/credentials.py">update</a>(credential_id, \*, vault_id, \*\*<a href="src/anthropic/types/beta/vaults/credential_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/vaults/beta_managed_agents_credential.py">BetaManagedAgentsCredential</a></code>
- <code title="get /v1/vaults/{vault_id}/credentials">client.beta.vaults.credentials.<a href="./src/anthropic/resources/beta/vaults/credentials.py">list</a>(vault_id, \*\*<a href="src/anthropic/types/beta/vaults/credential_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/vaults/beta_managed_agents_credential.py">SyncPageCursor[BetaManagedAgentsCredential]</a></code>
- <code title="delete /v1/vaults/{vault_id}/credentials/{credential_id}">client.beta.vaults.credentials.<a href="./src/anthropic/resources/beta/vaults/credentials.py">delete</a>(credential_id, \*, vault_id) -> <a href="./src/anthropic/types/beta/vaults/beta_managed_agents_deleted_credential.py">BetaManagedAgentsDeletedCredential</a></code>
- <code title="post /v1/vaults/{vault_id}/credentials/{credential_id}/archive">client.beta.vaults.credentials.<a href="./src/anthropic/resources/beta/vaults/credentials.py">archive</a>(credential_id, \*, vault_id) -> <a href="./src/anthropic/types/beta/vaults/beta_managed_agents_credential.py">BetaManagedAgentsCredential</a></code>
- <code title="post /v1/vaults/{vault_id}/credentials/{credential_id}/mcp_oauth_validate">client.beta.vaults.credentials.<a href="./src/anthropic/resources/beta/vaults/credentials.py">mcp_oauth_validate</a>(credential_id, \*, vault_id) -> <a href="./src/anthropic/types/beta/vaults/beta_managed_agents_credential_validation.py">BetaManagedAgentsCredentialValidation</a></code>

## MemoryStores

Types:

```python
from anthropic.types.beta import BetaManagedAgentsDeletedMemoryStore, BetaManagedAgentsMemoryStore
```

Methods:

- <code title="post /v1/memory_stores">client.beta.memory_stores.<a href="./src/anthropic/resources/beta/memory_stores/memory_stores.py">create</a>(\*\*<a href="src/anthropic/types/beta/memory_store_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_managed_agents_memory_store.py">BetaManagedAgentsMemoryStore</a></code>
- <code title="get /v1/memory_stores/{memory_store_id}">client.beta.memory_stores.<a href="./src/anthropic/resources/beta/memory_stores/memory_stores.py">retrieve</a>(memory_store_id) -> <a href="./src/anthropic/types/beta/beta_managed_agents_memory_store.py">BetaManagedAgentsMemoryStore</a></code>
- <code title="post /v1/memory_stores/{memory_store_id}">client.beta.memory_stores.<a href="./src/anthropic/resources/beta/memory_stores/memory_stores.py">update</a>(memory_store_id, \*\*<a href="src/anthropic/types/beta/memory_store_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_managed_agents_memory_store.py">BetaManagedAgentsMemoryStore</a></code>
- <code title="get /v1/memory_stores">client.beta.memory_stores.<a href="./src/anthropic/resources/beta/memory_stores/memory_stores.py">list</a>(\*\*<a href="src/anthropic/types/beta/memory_store_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_managed_agents_memory_store.py">SyncPageCursor[BetaManagedAgentsMemoryStore]</a></code>
- <code title="delete /v1/memory_stores/{memory_store_id}">client.beta.memory_stores.<a href="./src/anthropic/resources/beta/memory_stores/memory_stores.py">delete</a>(memory_store_id) -> <a href="./src/anthropic/types/beta/beta_managed_agents_deleted_memory_store.py">BetaManagedAgentsDeletedMemoryStore</a></code>
- <code title="post /v1/memory_stores/{memory_store_id}/archive">client.beta.memory_stores.<a href="./src/anthropic/resources/beta/memory_stores/memory_stores.py">archive</a>(memory_store_id) -> <a href="./src/anthropic/types/beta/beta_managed_agents_memory_store.py">BetaManagedAgentsMemoryStore</a></code>

### Memories

Types:

```python
from anthropic.types.beta.memory_stores import (
    BetaManagedAgentsDeletedMemory,
    BetaManagedAgentsMemory,
    BetaManagedAgentsMemoryListItem,
    BetaManagedAgentsMemoryPrefix,
    BetaManagedAgentsMemoryView,
    BetaManagedAgentsPreconditionParam,
)
```

Methods:

- <code title="post /v1/memory_stores/{memory_store_id}/memories">client.beta.memory_stores.memories.<a href="./src/anthropic/resources/beta/memory_stores/memories.py">create</a>(memory_store_id, \*\*<a href="src/anthropic/types/beta/memory_stores/memory_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/memory_stores/beta_managed_agents_memory.py">BetaManagedAgentsMemory</a></code>
- <code title="get /v1/memory_stores/{memory_store_id}/memories/{memory_id}">client.beta.memory_stores.memories.<a href="./src/anthropic/resources/beta/memory_stores/memories.py">retrieve</a>(memory_id, \*, memory_store_id, \*\*<a href="src/anthropic/types/beta/memory_stores/memory_retrieve_params.py">params</a>) -> <a href="./src/anthropic/types/beta/memory_stores/beta_managed_agents_memory.py">BetaManagedAgentsMemory</a></code>
- <code title="post /v1/memory_stores/{memory_store_id}/memories/{memory_id}">client.beta.memory_stores.memories.<a href="./src/anthropic/resources/beta/memory_stores/memories.py">update</a>(memory_id, \*, memory_store_id, \*\*<a href="src/anthropic/types/beta/memory_stores/memory_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/memory_stores/beta_managed_agents_memory.py">BetaManagedAgentsMemory</a></code>
- <code title="get /v1/memory_stores/{memory_store_id}/memories">client.beta.memory_stores.memories.<a href="./src/anthropic/resources/beta/memory_stores/memories.py">list</a>(memory_store_id, \*\*<a href="src/anthropic/types/beta/memory_stores/memory_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/memory_stores/beta_managed_agents_memory_list_item.py">SyncPageCursor[BetaManagedAgentsMemoryListItem]</a></code>
- <code title="delete /v1/memory_stores/{memory_store_id}/memories/{memory_id}">client.beta.memory_stores.memories.<a href="./src/anthropic/resources/beta/memory_stores/memories.py">delete</a>(memory_id, \*, memory_store_id, \*\*<a href="src/anthropic/types/beta/memory_stores/memory_delete_params.py">params</a>) -> <a href="./src/anthropic/types/beta/memory_stores/beta_managed_agents_deleted_memory.py">BetaManagedAgentsDeletedMemory</a></code>

### MemoryVersions

Types:

```python
from anthropic.types.beta.memory_stores import (
    BetaManagedAgentsActor,
    BetaManagedAgentsAPIActor,
    BetaManagedAgentsMemoryVersion,
    BetaManagedAgentsMemoryVersionOperation,
    BetaManagedAgentsServiceAccountActor,
    BetaManagedAgentsSessionActor,
    BetaManagedAgentsUserActor,
)
```

Methods:

- <code title="get /v1/memory_stores/{memory_store_id}/memory_versions/{memory_version_id}">client.beta.memory_stores.memory_versions.<a href="./src/anthropic/resources/beta/memory_stores/memory_versions.py">retrieve</a>(memory_version_id, \*, memory_store_id, \*\*<a href="src/anthropic/types/beta/memory_stores/memory_version_retrieve_params.py">params</a>) -> <a href="./src/anthropic/types/beta/memory_stores/beta_managed_agents_memory_version.py">BetaManagedAgentsMemoryVersion</a></code>
- <code title="get /v1/memory_stores/{memory_store_id}/memory_versions">client.beta.memory_stores.memory_versions.<a href="./src/anthropic/resources/beta/memory_stores/memory_versions.py">list</a>(memory_store_id, \*\*<a href="src/anthropic/types/beta/memory_stores/memory_version_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/memory_stores/beta_managed_agents_memory_version.py">SyncPageCursor[BetaManagedAgentsMemoryVersion]</a></code>
- <code title="post /v1/memory_stores/{memory_store_id}/memory_versions/{memory_version_id}/redact">client.beta.memory_stores.memory_versions.<a href="./src/anthropic/resources/beta/memory_stores/memory_versions.py">redact</a>(memory_version_id, \*, memory_store_id) -> <a href="./src/anthropic/types/beta/memory_stores/beta_managed_agents_memory_version.py">BetaManagedAgentsMemoryVersion</a></code>

## Files

Types:

```python
from anthropic.types.beta import BetaDeletedFile, BetaFileMetadata, BetaFileScope
```

Methods:

- <code title="get /v1/files">client.beta.files.<a href="./src/anthropic/resources/beta/files.py">list</a>(\*\*<a href="src/anthropic/types/beta/file_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_file_metadata.py">SyncPageCursor[BetaFileMetadata]</a></code>
- <code title="delete /v1/files/{file_id}">client.beta.files.<a href="./src/anthropic/resources/beta/files.py">delete</a>(file_id) -> <a href="./src/anthropic/types/beta/beta_deleted_file.py">BetaDeletedFile</a></code>
- <code title="get /v1/files/{file_id}/content">client.beta.files.<a href="./src/anthropic/resources/beta/files.py">download</a>(file_id) -> BinaryAPIResponse</code>
- <code title="get /v1/files/{file_id}">client.beta.files.<a href="./src/anthropic/resources/beta/files.py">retrieve_metadata</a>(file_id) -> <a href="./src/anthropic/types/beta/beta_file_metadata.py">BetaFileMetadata</a></code>
- <code title="post /v1/files">client.beta.files.<a href="./src/anthropic/resources/beta/files.py">upload</a>(\*\*<a href="src/anthropic/types/beta/file_upload_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_file_metadata.py">BetaFileMetadata</a></code>

## Skills

Types:

```python
from anthropic.types.beta import BetaDeletedSkill, BetaSkill, BetaSkillSource
```

Methods:

- <code title="post /v1/skills">client.beta.skills.<a href="./src/anthropic/resources/beta/skills/skills.py">create</a>(\*\*<a href="src/anthropic/types/beta/skill_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_skill.py">BetaSkill</a></code>
- <code title="get /v1/skills/{skill_id}">client.beta.skills.<a href="./src/anthropic/resources/beta/skills/skills.py">retrieve</a>(skill_id) -> <a href="./src/anthropic/types/beta/beta_skill.py">BetaSkill</a></code>
- <code title="get /v1/skills">client.beta.skills.<a href="./src/anthropic/resources/beta/skills/skills.py">list</a>(\*\*<a href="src/anthropic/types/beta/skill_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_skill.py">SyncPageCursor[BetaSkill]</a></code>
- <code title="delete /v1/skills/{skill_id}">client.beta.skills.<a href="./src/anthropic/resources/beta/skills/skills.py">delete</a>(skill_id) -> <a href="./src/anthropic/types/beta/beta_deleted_skill.py">BetaDeletedSkill</a></code>

### Versions

Types:

```python
from anthropic.types.beta.skills import BetaDeletedSkillVersion, BetaSkillVersion
```

Methods:

- <code title="post /v1/skills/{skill_id}/versions">client.beta.skills.versions.<a href="./src/anthropic/resources/beta/skills/versions.py">create</a>(skill_id, \*\*<a href="src/anthropic/types/beta/skills/version_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/skills/beta_skill_version.py">BetaSkillVersion</a></code>
- <code title="get /v1/skills/{skill_id}/versions/{version}">client.beta.skills.versions.<a href="./src/anthropic/resources/beta/skills/versions.py">retrieve</a>(version, \*, skill_id) -> <a href="./src/anthropic/types/beta/skills/beta_skill_version.py">BetaSkillVersion</a></code>
- <code title="get /v1/skills/{skill_id}/versions">client.beta.skills.versions.<a href="./src/anthropic/resources/beta/skills/versions.py">list</a>(skill_id, \*\*<a href="src/anthropic/types/beta/skills/version_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/skills/beta_skill_version.py">SyncPageCursor[BetaSkillVersion]</a></code>
- <code title="delete /v1/skills/{skill_id}/versions/{version}">client.beta.skills.versions.<a href="./src/anthropic/resources/beta/skills/versions.py">delete</a>(version, \*, skill_id) -> <a href="./src/anthropic/types/beta/skills/beta_deleted_skill_version.py">BetaDeletedSkillVersion</a></code>
- <code title="get /v1/skills/{skill_id}/versions/{version}/content">client.beta.skills.versions.<a href="./src/anthropic/resources/beta/skills/versions.py">download</a>(version, \*, skill_id) -> BinaryAPIResponse</code>

## Webhooks

Types:

```python
from anthropic.types.beta import (
    BetaWebhookAgentArchivedEventData,
    BetaWebhookAgentCreatedEventData,
    BetaWebhookAgentDeletedEventData,
    BetaWebhookAgentUpdatedEventData,
    BetaWebhookDeploymentArchivedEventData,
    BetaWebhookDeploymentCreatedEventData,
    BetaWebhookDeploymentDeletedEventData,
    BetaWebhookDeploymentPausedEventData,
    BetaWebhookDeploymentRunFailedEventData,
    BetaWebhookDeploymentRunStartedEventData,
    BetaWebhookDeploymentRunSucceededEventData,
    BetaWebhookDeploymentUnpausedEventData,
    BetaWebhookDeploymentUpdatedEventData,
    BetaWebhookEnvironmentArchivedEventData,
    BetaWebhookEnvironmentCreatedEventData,
    BetaWebhookEnvironmentDeletedEventData,
    BetaWebhookEnvironmentUpdatedEventData,
    BetaWebhookEvent,
    BetaWebhookEventData,
    BetaWebhookExternalKeyFailedEventData,
    BetaWebhookExternalKeyRecoveredEventData,
    BetaWebhookExternalStorageFailedEventData,
    BetaWebhookExternalStorageRecoveredEventData,
    BetaWebhookMemoryStoreArchivedEventData,
    BetaWebhookMemoryStoreCreatedEventData,
    BetaWebhookMemoryStoreDeletedEventData,
    BetaWebhookSessionArchivedEventData,
    BetaWebhookSessionBudgetReachedEventData,
    BetaWebhookSessionCreatedEventData,
    BetaWebhookSessionDeletedEventData,
    BetaWebhookSessionIdledEventData,
    BetaWebhookSessionOutcomeEvaluationEndedEventData,
    BetaWebhookSessionPendingEventData,
    BetaWebhookSessionRequiresActionEventData,
    BetaWebhookSessionRunningEventData,
    BetaWebhookSessionStatusIdledEventData,
    BetaWebhookSessionStatusRescheduledEventData,
    BetaWebhookSessionStatusRunStartedEventData,
    BetaWebhookSessionStatusTerminatedEventData,
    BetaWebhookSessionThreadCreatedEventData,
    BetaWebhookSessionThreadIdledEventData,
    BetaWebhookSessionThreadTerminatedEventData,
    BetaWebhookSessionUpdatedEventData,
    BetaWebhookUserProfileEnforcementActionOpenedEventData,
    BetaWebhookUserProfileEnforcementActionResolvedEventData,
    BetaWebhookUserProfileProgramStatusUpdatedEventData,
    BetaWebhookVaultArchivedEventData,
    BetaWebhookVaultCreatedEventData,
    BetaWebhookVaultCredentialArchivedEventData,
    BetaWebhookVaultCredentialCreatedEventData,
    BetaWebhookVaultCredentialDeletedEventData,
    BetaWebhookVaultCredentialRefreshFailedEventData,
    BetaWebhookVaultDeletedEventData,
    UnwrapWebhookEvent,
)
```

## UserProfiles

Types:

```python
from anthropic.types.beta import (
    BetaDeletedUserProfile,
    BetaUserProfile,
    BetaUserProfileCyberProgram,
    BetaUserProfileCyberRequirements,
    BetaUserProfileCyberTier,
    BetaUserProfileEfsFeature,
    BetaUserProfileEfsProgram,
    BetaUserProfileEnforcementAction,
    BetaUserProfileEnforcementActionBan,
    BetaUserProfileEnforcementActionNextStep,
    BetaUserProfileEnforcementActionReason,
    BetaUserProfileEnforcementActionRestriction,
    BetaUserProfileEnforcementStatus,
    BetaUserProfileEnrollmentURL,
    BetaUserProfileExternalUserDetails,
    BetaUserProfileExternalUserDetailsParams,
    BetaUserProfilePolicyAttestation,
    BetaUserProfilePolicyAttestationDefinition,
    BetaUserProfilePolicyAttestationDefinitionParam,
    BetaUserProfilePolicyAttestationListMatch,
    BetaUserProfilePolicyAttestationListMatchParam,
    BetaUserProfilePolicyAttestationParams,
    BetaUserProfilePolicyAttestationUnspecified,
    BetaUserProfileProgramStatus,
    BetaUserProfilePrograms,
)
```

Methods:

- <code title="post /v1/user_profiles">client.beta.user_profiles.<a href="./src/anthropic/resources/beta/user_profiles/user_profiles.py">create</a>(\*\*<a href="src/anthropic/types/beta/user_profile_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_user_profile.py">BetaUserProfile</a></code>
- <code title="get /v1/user_profiles/{user_profile_id}">client.beta.user_profiles.<a href="./src/anthropic/resources/beta/user_profiles/user_profiles.py">retrieve</a>(user_profile_id) -> <a href="./src/anthropic/types/beta/beta_user_profile.py">BetaUserProfile</a></code>
- <code title="post /v1/user_profiles/{user_profile_id}">client.beta.user_profiles.<a href="./src/anthropic/resources/beta/user_profiles/user_profiles.py">update</a>(user_profile_id, \*\*<a href="src/anthropic/types/beta/user_profile_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_user_profile.py">BetaUserProfile</a></code>
- <code title="get /v1/user_profiles">client.beta.user_profiles.<a href="./src/anthropic/resources/beta/user_profiles/user_profiles.py">list</a>(\*\*<a href="src/anthropic/types/beta/user_profile_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_user_profile.py">SyncPageCursor[BetaUserProfile]</a></code>
- <code title="delete /v1/user_profiles/{user_profile_id}">client.beta.user_profiles.<a href="./src/anthropic/resources/beta/user_profiles/user_profiles.py">delete</a>(user_profile_id) -> <a href="./src/anthropic/types/beta/beta_deleted_user_profile.py">BetaDeletedUserProfile</a></code>
- <code title="post /v1/user_profiles/{user_profile_id}/enrollment_url">client.beta.user_profiles.<a href="./src/anthropic/resources/beta/user_profiles/user_profiles.py">create_enrollment_url</a>(user_profile_id) -> <a href="./src/anthropic/types/beta/beta_user_profile_enrollment_url.py">BetaUserProfileEnrollmentURL</a></code>

### ActionURLs

Types:

```python
from anthropic.types.beta.user_profiles import (
    BetaUserProfileActionURL,
    BetaUserProfileEnrollEndUserActionParam,
)
```

Methods:

- <code title="post /v1/user_profiles/{user_profile_id}/action_urls">client.beta.user_profiles.action_urls.<a href="./src/anthropic/resources/beta/user_profiles/action_urls.py">create</a>(user_profile_id, \*\*<a href="src/anthropic/types/beta/user_profiles/action_url_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/user_profiles/beta_user_profile_action_url.py">BetaUserProfileActionURL</a></code>

### EligibilityLists

Types:

```python
from anthropic.types.beta.user_profiles import (
    BetaEligibilityList,
    BetaEligibilityListFile,
    BetaEligibilityListFileRetiredErrorDetails,
    BetaEligibilityListNotFoundErrorDetails,
    BetaEligibilityListFileRetiredError,
    BetaEligibilityListNotFoundError,
)
```

Methods:

- <code title="get /v1/user_profiles/eligibility_lists/{eligibility_list_id}">client.beta.user_profiles.eligibility_lists.<a href="./src/anthropic/resources/beta/user_profiles/eligibility_lists.py">retrieve</a>(eligibility_list_id) -> <a href="./src/anthropic/types/beta/user_profiles/beta_eligibility_list.py">BetaEligibilityList</a></code>
- <code title="get /v1/user_profiles/eligibility_lists">client.beta.user_profiles.eligibility_lists.<a href="./src/anthropic/resources/beta/user_profiles/eligibility_lists.py">list</a>(\*\*<a href="src/anthropic/types/beta/user_profiles/eligibility_list_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/user_profiles/beta_eligibility_list.py">SyncPageCursor[BetaEligibilityList]</a></code>
- <code title="get /v1/user_profiles/eligibility_lists/{eligibility_list_id}/content">client.beta.user_profiles.eligibility_lists.<a href="./src/anthropic/resources/beta/user_profiles/eligibility_lists.py">download</a>(eligibility_list_id) -> BinaryAPIResponse</code>

### Providers

#### Google

##### DataControls

Types:

```python
from anthropic.types.beta.user_profiles.providers.google import (
    BetaGoogleManagedBucketReference,
    BetaGoogleManagedBucketReferenceParam,
    BetaGoogleManagedCMEKControl,
    BetaGoogleManagedCMEKControlParams,
    BetaGoogleManagedCMEKDisabled,
    BetaGoogleManagedCMEKDisabledParams,
    BetaGoogleManagedCMEKEnabled,
    BetaGoogleManagedCMEKEnabledParams,
    BetaGoogleManagedCMEKRegionActive,
    BetaGoogleManagedCMEKRegionFailed,
    BetaGoogleManagedCMEKRegionNotConfigured,
    BetaGoogleManagedCMEKRegionPending,
    BetaGoogleManagedCMEKRegionStatus,
    BetaGoogleManagedCMEKRegionSuspended,
    BetaGoogleManagedDataControls,
    BetaGoogleManagedRetiredBucket,
    BetaGoogleManagedRetiredKey,
    BetaGoogleManagedStorageBucket,
    BetaGoogleManagedStorageControl,
    BetaGoogleManagedStorageControlParams,
    BetaGoogleManagedStorageDisabled,
    BetaGoogleManagedStorageDisabledParams,
    BetaGoogleManagedStorageEnabled,
    BetaGoogleManagedStorageEnabledParams,
    BetaGoogleManagedStorageFailedCheck,
    BetaGoogleManagedStorageRegionActive,
    BetaGoogleManagedStorageRegionFailed,
    BetaGoogleManagedStorageRegionNotConfigured,
    BetaGoogleManagedStorageRegionPending,
    BetaGoogleManagedStorageRegionStatus,
    BetaGoogleManagedStorageRegionSuspended,
)
```

Methods:

- <code title="get /v1/user_profiles/{user_profile_id}/providers/google/data_controls">client.beta.user_profiles.providers.google.data_controls.<a href="./src/anthropic/resources/beta/user_profiles/providers/google/data_controls.py">retrieve</a>(user_profile_id) -> <a href="./src/anthropic/types/beta/user_profiles/providers/google/beta_google_managed_data_controls.py">BetaGoogleManagedDataControls</a></code>
- <code title="post /v1/user_profiles/{user_profile_id}/providers/google/data_controls">client.beta.user_profiles.providers.google.data_controls.<a href="./src/anthropic/resources/beta/user_profiles/providers/google/data_controls.py">update</a>(user_profile_id, \*\*<a href="src/anthropic/types/beta/user_profiles/providers/google/data_control_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/user_profiles/providers/google/beta_google_managed_data_controls.py">BetaGoogleManagedDataControls</a></code>

## Dreams

Types:

```python
from anthropic.types.beta import (
    BetaDream,
    BetaDreamErrorObject,
    BetaDreamInput,
    BetaDreamInputParam,
    BetaDreamMemoryStoreInput,
    BetaDreamMemoryStoreInputParam,
    BetaDreamModelConfig,
    BetaDreamModelConfigParam,
    BetaDreamOutput,
    BetaDreamSessionsInput,
    BetaDreamSessionsInputParam,
    BetaDreamStatus,
    BetaDreamUsage,
    BetaOutputBehavior,
    BetaOutputBehaviorParam,
    BetaOutputBehaviorCreateNew,
    BetaOutputBehaviorCreateNewParam,
    BetaOutputBehaviorUpdateExisting,
    BetaOutputBehaviorUpdateExistingParam,
    BetaDreamError,
)
```

Methods:

- <code title="post /v1/dreams">client.beta.dreams.<a href="./src/anthropic/resources/beta/dreams.py">create</a>(\*\*<a href="src/anthropic/types/beta/dream_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_dream.py">BetaDream</a></code>
- <code title="get /v1/dreams/{dream_id}">client.beta.dreams.<a href="./src/anthropic/resources/beta/dreams.py">retrieve</a>(dream_id) -> <a href="./src/anthropic/types/beta/beta_dream.py">BetaDream</a></code>
- <code title="get /v1/dreams">client.beta.dreams.<a href="./src/anthropic/resources/beta/dreams.py">list</a>(\*\*<a href="src/anthropic/types/beta/dream_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_dream.py">SyncPageCursor[BetaDream]</a></code>
- <code title="post /v1/dreams/{dream_id}/archive">client.beta.dreams.<a href="./src/anthropic/resources/beta/dreams.py">archive</a>(dream_id) -> <a href="./src/anthropic/types/beta/beta_dream.py">BetaDream</a></code>
- <code title="post /v1/dreams/{dream_id}/cancel">client.beta.dreams.<a href="./src/anthropic/resources/beta/dreams.py">cancel</a>(dream_id) -> <a href="./src/anthropic/types/beta/beta_dream.py">BetaDream</a></code>

## Tunnels

Types:

```python
from anthropic.types.beta import BetaTunnel, BetaTunnelToken
```

Methods:

- <code title="post /v1/tunnels">client.beta.tunnels.<a href="./src/anthropic/resources/beta/tunnels/tunnels.py">create</a>(\*\*<a href="src/anthropic/types/beta/tunnel_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_tunnel.py">BetaTunnel</a></code>
- <code title="get /v1/tunnels/{tunnel_id}">client.beta.tunnels.<a href="./src/anthropic/resources/beta/tunnels/tunnels.py">retrieve</a>(tunnel_id) -> <a href="./src/anthropic/types/beta/beta_tunnel.py">BetaTunnel</a></code>
- <code title="get /v1/tunnels">client.beta.tunnels.<a href="./src/anthropic/resources/beta/tunnels/tunnels.py">list</a>(\*\*<a href="src/anthropic/types/beta/tunnel_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_tunnel.py">SyncPageCursor[BetaTunnel]</a></code>
- <code title="post /v1/tunnels/{tunnel_id}/archive">client.beta.tunnels.<a href="./src/anthropic/resources/beta/tunnels/tunnels.py">archive</a>(tunnel_id) -> <a href="./src/anthropic/types/beta/beta_tunnel.py">BetaTunnel</a></code>
- <code title="post /v1/tunnels/{tunnel_id}/reveal_token">client.beta.tunnels.<a href="./src/anthropic/resources/beta/tunnels/tunnels.py">reveal_token</a>(tunnel_id) -> <a href="./src/anthropic/types/beta/beta_tunnel_token.py">BetaTunnelToken</a></code>
- <code title="post /v1/tunnels/{tunnel_id}/rotate_token">client.beta.tunnels.<a href="./src/anthropic/resources/beta/tunnels/tunnels.py">rotate_token</a>(tunnel_id, \*\*<a href="src/anthropic/types/beta/tunnel_rotate_token_params.py">params</a>) -> <a href="./src/anthropic/types/beta/beta_tunnel_token.py">BetaTunnelToken</a></code>

### Certificates

Types:

```python
from anthropic.types.beta.tunnels import BetaTunnelCertificate
```

Methods:

- <code title="post /v1/tunnels/{tunnel_id}/certificates">client.beta.tunnels.certificates.<a href="./src/anthropic/resources/beta/tunnels/certificates.py">create</a>(tunnel_id, \*\*<a href="src/anthropic/types/beta/tunnels/certificate_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/tunnels/beta_tunnel_certificate.py">BetaTunnelCertificate</a></code>
- <code title="get /v1/tunnels/{tunnel_id}/certificates/{certificate_id}">client.beta.tunnels.certificates.<a href="./src/anthropic/resources/beta/tunnels/certificates.py">retrieve</a>(certificate_id, \*, tunnel_id) -> <a href="./src/anthropic/types/beta/tunnels/beta_tunnel_certificate.py">BetaTunnelCertificate</a></code>
- <code title="get /v1/tunnels/{tunnel_id}/certificates">client.beta.tunnels.certificates.<a href="./src/anthropic/resources/beta/tunnels/certificates.py">list</a>(tunnel_id, \*\*<a href="src/anthropic/types/beta/tunnels/certificate_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/tunnels/beta_tunnel_certificate.py">SyncPageCursor[BetaTunnelCertificate]</a></code>
- <code title="post /v1/tunnels/{tunnel_id}/certificates/{certificate_id}/archive">client.beta.tunnels.certificates.<a href="./src/anthropic/resources/beta/tunnels/certificates.py">archive</a>(certificate_id, \*, tunnel_id) -> <a href="./src/anthropic/types/beta/tunnels/beta_tunnel_certificate.py">BetaTunnelCertificate</a></code>

## Compliance

### Review

Types:

```python
from anthropic.types.beta.compliance import BetaComplianceReviewOrder
```

#### Cases

Types:

```python
from anthropic.types.beta.compliance.review import (
    BetaComplianceReviewCase,
    BetaComplianceReviewCaseCloseReason,
    BetaComplianceReviewCaseClosed,
    BetaComplianceReviewCaseOpen,
    BetaComplianceReviewCaseOrderBy,
    BetaComplianceReviewCaseStatus,
    BetaComplianceReviewCaseStatusFilter,
    BetaComplianceReviewDetermination,
    BetaComplianceReviewPolicyCategory,
    BetaComplianceReviewRefusalAction,
    BetaComplianceReviewTranscript,
    BetaComplianceReviewVerdictParam,
    BetaComplianceReviewViolatedPolicyCategory,
)
```

Methods:

- <code title="get /v1/compliance/review/cases/{case_id}">client.beta.compliance.review.cases.<a href="./src/anthropic/resources/beta/compliance/review/cases.py">retrieve</a>(case_id) -> <a href="./src/anthropic/types/beta/compliance/review/beta_compliance_review_case.py">BetaComplianceReviewCase</a></code>
- <code title="get /v1/compliance/review/cases">client.beta.compliance.review.cases.<a href="./src/anthropic/resources/beta/compliance/review/cases.py">list</a>(\*\*<a href="src/anthropic/types/beta/compliance/review/case_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/compliance/review/beta_compliance_review_case.py">SyncPageCursor[BetaComplianceReviewCase]</a></code>
- <code title="post /v1/compliance/review/cases/{case_id}/respond">client.beta.compliance.review.cases.<a href="./src/anthropic/resources/beta/compliance/review/cases.py">respond</a>(case_id, \*\*<a href="src/anthropic/types/beta/compliance/review/case_respond_params.py">params</a>) -> <a href="./src/anthropic/types/beta/compliance/review/beta_compliance_review_case.py">BetaComplianceReviewCase</a></code>

#### Notices

Types:

```python
from anthropic.types.beta.compliance.review import (
    BetaComplianceReviewNotice,
    BetaComplianceReviewNoticeKind,
)
```

Methods:

- <code title="get /v1/compliance/review/notices">client.beta.compliance.review.notices.<a href="./src/anthropic/resources/beta/compliance/review/notices.py">list</a>(\*\*<a href="src/anthropic/types/beta/compliance/review/notice_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/compliance/review/beta_compliance_review_notice.py">SyncPageCursor[BetaComplianceReviewNotice]</a></code>

#### Items

Types:

```python
from anthropic.types.beta.compliance.review import (
    BetaComplianceReviewActor,
    BetaComplianceReviewAPIActor,
    BetaComplianceReviewContentNotCaptured,
    BetaComplianceReviewContentUnavailableReason,
    BetaComplianceReviewCreateMessageContent,
    BetaComplianceReviewItem,
    BetaComplianceReviewMessageDetails,
    BetaComplianceReviewSafeguardsReason,
    BetaComplianceReviewServiceAccountActor,
    BetaComplianceReviewStoredCopyUnavailable,
    BetaComplianceReviewUserActor,
)
```

Methods:

- <code title="get /v1/compliance/review/items/{item_id}">client.beta.compliance.review.items.<a href="./src/anthropic/resources/beta/compliance/review/items.py">retrieve</a>(item_id) -> <a href="./src/anthropic/types/beta/compliance/review/beta_compliance_review_item.py">BetaComplianceReviewItem</a></code>

## Organization

Types:

```python
from anthropic.types.beta import (
    BetaApprovalRequiredErrorDetails,
    BetaAuthorizationCheckUnavailableErrorDetails,
    BetaHumanReviewNotAvailableErrorDetails,
    BetaInvalidTagValueErrorDetails,
    BetaLegalAttestationRequiredErrorDetails,
    BetaOrganization,
    BetaOrganizationNotEligibleErrorDetails,
    BetaOrganizationRole,
    BetaReportPageTooLargeErrorDetails,
    BetaTooManyReportGroupsErrorDetails,
    BetaApprovalRequiredError,
    BetaHumanReviewNotAvailableError,
    BetaInvalidTagValueError,
    BetaLegalAttestationRequiredError,
    BetaOrganizationNotEligibleError,
    BetaReportPageTooLargeError,
    BetaTooManyReportGroupsError,
    BetaAuthorizationCheckUnavailableError,
)
```

Methods:

- <code title="get /v1/organizations/me">client.beta.organization.<a href="./src/anthropic/resources/beta/organization/organization.py">retrieve</a>() -> <a href="./src/anthropic/types/beta/beta_organization.py">BetaOrganization</a></code>

### APIKeys

Types:

```python
from anthropic.types.beta.organization import (
    BetaAPIKey,
    BetaAPIKeyCreatedBy,
    BetaAPIKeyOrganizationScope,
    BetaAPIKeyServiceAccountActor,
    BetaAPIKeyType,
    BetaAPIKeyUserActor,
    BetaAPIKeyWorkspaceScope,
)
```

Methods:

- <code title="get /v1/organizations/api_keys/{api_key_id}">client.beta.organization.api_keys.<a href="./src/anthropic/resources/beta/organization/api_keys.py">retrieve</a>(api_key_id) -> <a href="./src/anthropic/types/beta/organization/beta_api_key.py">BetaAPIKey</a></code>
- <code title="post /v1/organizations/api_keys/{api_key_id}">client.beta.organization.api_keys.<a href="./src/anthropic/resources/beta/organization/api_keys.py">update</a>(api_key_id, \*\*<a href="src/anthropic/types/beta/organization/api_key_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_api_key.py">BetaAPIKey</a></code>
- <code title="get /v1/organizations/api_keys">client.beta.organization.api_keys.<a href="./src/anthropic/resources/beta/organization/api_keys.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/api_key_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_api_key.py">SyncPage[BetaAPIKey]</a></code>

### ExternalKeys

Types:

```python
from anthropic.types.beta.organization import (
    BetaAWSExternalKeyConfig,
    BetaAWSExternalKeyConfigParam,
    BetaAzureExternalKeyConfig,
    BetaAzureExternalKeyConfigParam,
    BetaExternalKey,
    BetaExternalKeyAttachedAttachment,
    BetaExternalKeyUnattachedAttachment,
    BetaGCPExternalKeyConfig,
    BetaGCPExternalKeyConfigParam,
    ExternalKeyDeleteResponse,
    ExternalKeyValidateResponse,
)
```

Methods:

- <code title="post /v1/organizations/external_keys">client.beta.organization.external_keys.<a href="./src/anthropic/resources/beta/organization/external_keys.py">create</a>(\*\*<a href="src/anthropic/types/beta/organization/external_key_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_external_key.py">BetaExternalKey</a></code>
- <code title="get /v1/organizations/external_keys/{external_key_id}">client.beta.organization.external_keys.<a href="./src/anthropic/resources/beta/organization/external_keys.py">retrieve</a>(external_key_id) -> <a href="./src/anthropic/types/beta/organization/beta_external_key.py">BetaExternalKey</a></code>
- <code title="post /v1/organizations/external_keys/{external_key_id}">client.beta.organization.external_keys.<a href="./src/anthropic/resources/beta/organization/external_keys.py">update</a>(external_key_id, \*\*<a href="src/anthropic/types/beta/organization/external_key_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_external_key.py">BetaExternalKey</a></code>
- <code title="get /v1/organizations/external_keys">client.beta.organization.external_keys.<a href="./src/anthropic/resources/beta/organization/external_keys.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/external_key_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_external_key.py">SyncPageCursor[BetaExternalKey]</a></code>
- <code title="delete /v1/organizations/external_keys/{external_key_id}">client.beta.organization.external_keys.<a href="./src/anthropic/resources/beta/organization/external_keys.py">delete</a>(external_key_id) -> <a href="./src/anthropic/types/beta/organization/external_key_delete_response.py">ExternalKeyDeleteResponse</a></code>
- <code title="post /v1/organizations/external_keys/{external_key_id}/validate">client.beta.organization.external_keys.<a href="./src/anthropic/resources/beta/organization/external_keys.py">validate</a>(external_key_id) -> <a href="./src/anthropic/types/beta/organization/external_key_validate_response.py">ExternalKeyValidateResponse</a></code>

### Federation

#### Issuers

Types:

```python
from anthropic.types.beta.organization.federation import (
    BetaFederationIssuer,
    BetaFederationIssuerPollStatus,
    BetaJWKSDiscovery,
    BetaJWKSDiscoveryParam,
    BetaJWKSExplicitURL,
    BetaJWKSExplicitURLParam,
    BetaJWKSInline,
    BetaJWKSInlineParam,
)
```

Methods:

- <code title="post /v1/organizations/federation_issuers">client.beta.organization.federation.issuers.<a href="./src/anthropic/resources/beta/organization/federation/issuers.py">create</a>(\*\*<a href="src/anthropic/types/beta/organization/federation/issuer_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/federation/beta_federation_issuer.py">BetaFederationIssuer</a></code>
- <code title="get /v1/organizations/federation_issuers/{federation_issuer_id}">client.beta.organization.federation.issuers.<a href="./src/anthropic/resources/beta/organization/federation/issuers.py">retrieve</a>(federation_issuer_id) -> <a href="./src/anthropic/types/beta/organization/federation/beta_federation_issuer.py">BetaFederationIssuer</a></code>
- <code title="post /v1/organizations/federation_issuers/{federation_issuer_id}">client.beta.organization.federation.issuers.<a href="./src/anthropic/resources/beta/organization/federation/issuers.py">update</a>(federation_issuer_id, \*\*<a href="src/anthropic/types/beta/organization/federation/issuer_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/federation/beta_federation_issuer.py">BetaFederationIssuer</a></code>
- <code title="get /v1/organizations/federation_issuers">client.beta.organization.federation.issuers.<a href="./src/anthropic/resources/beta/organization/federation/issuers.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/federation/issuer_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/federation/beta_federation_issuer.py">SyncPageCursor[BetaFederationIssuer]</a></code>
- <code title="post /v1/organizations/federation_issuers/{federation_issuer_id}/archive">client.beta.organization.federation.issuers.<a href="./src/anthropic/resources/beta/organization/federation/issuers.py">archive</a>(federation_issuer_id) -> <a href="./src/anthropic/types/beta/organization/federation/beta_federation_issuer.py">BetaFederationIssuer</a></code>

#### Rules

Types:

```python
from anthropic.types.beta.organization.federation import (
    BetaFederationRule,
    BetaFederationRuleMatch,
    BetaFederationRuleMatchParam,
    BetaFederationRuleWorkspace,
    BetaServiceAccountTarget,
    BetaServiceAccountTargetParam,
)
```

Methods:

- <code title="post /v1/organizations/federation_rules">client.beta.organization.federation.rules.<a href="./src/anthropic/resources/beta/organization/federation/rules/rules.py">create</a>(\*\*<a href="src/anthropic/types/beta/organization/federation/rule_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/federation/beta_federation_rule.py">BetaFederationRule</a></code>
- <code title="get /v1/organizations/federation_rules/{federation_rule_id}">client.beta.organization.federation.rules.<a href="./src/anthropic/resources/beta/organization/federation/rules/rules.py">retrieve</a>(federation_rule_id) -> <a href="./src/anthropic/types/beta/organization/federation/beta_federation_rule.py">BetaFederationRule</a></code>
- <code title="post /v1/organizations/federation_rules/{federation_rule_id}">client.beta.organization.federation.rules.<a href="./src/anthropic/resources/beta/organization/federation/rules/rules.py">update</a>(federation_rule_id, \*\*<a href="src/anthropic/types/beta/organization/federation/rule_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/federation/beta_federation_rule.py">BetaFederationRule</a></code>
- <code title="get /v1/organizations/federation_rules">client.beta.organization.federation.rules.<a href="./src/anthropic/resources/beta/organization/federation/rules/rules.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/federation/rule_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/federation/beta_federation_rule.py">SyncPageCursor[BetaFederationRule]</a></code>
- <code title="post /v1/organizations/federation_rules/{federation_rule_id}/archive">client.beta.organization.federation.rules.<a href="./src/anthropic/resources/beta/organization/federation/rules/rules.py">archive</a>(federation_rule_id) -> <a href="./src/anthropic/types/beta/organization/federation/beta_federation_rule.py">BetaFederationRule</a></code>

##### Workspaces

Types:

```python
from anthropic.types.beta.organization.federation.rules import WorkspaceRemoveResponse
```

Methods:

- <code title="get /v1/organizations/federation_rules/{federation_rule_id}/workspaces">client.beta.organization.federation.rules.workspaces.<a href="./src/anthropic/resources/beta/organization/federation/rules/workspaces.py">list</a>(federation_rule_id, \*\*<a href="src/anthropic/types/beta/organization/federation/rules/workspace_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/federation/beta_federation_rule_workspace.py">SyncPageCursor[BetaFederationRuleWorkspace]</a></code>
- <code title="post /v1/organizations/federation_rules/{federation_rule_id}/workspaces">client.beta.organization.federation.rules.workspaces.<a href="./src/anthropic/resources/beta/organization/federation/rules/workspaces.py">add</a>(federation_rule_id, \*\*<a href="src/anthropic/types/beta/organization/federation/rules/workspace_add_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/federation/beta_federation_rule_workspace.py">BetaFederationRuleWorkspace</a></code>
- <code title="delete /v1/organizations/federation_rules/{federation_rule_id}/workspaces/{workspace_id}">client.beta.organization.federation.rules.workspaces.<a href="./src/anthropic/resources/beta/organization/federation/rules/workspaces.py">remove</a>(workspace_id, \*, federation_rule_id) -> <a href="./src/anthropic/types/beta/organization/federation/rules/workspace_remove_response.py">WorkspaceRemoveResponse</a></code>

### Invites

Types:

```python
from anthropic.types.beta.organization import BetaOrganizationInvite, InviteDeleteResponse
```

Methods:

- <code title="post /v1/organizations/invites">client.beta.organization.invites.<a href="./src/anthropic/resources/beta/organization/invites.py">create</a>(\*\*<a href="src/anthropic/types/beta/organization/invite_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_organization_invite.py">BetaOrganizationInvite</a></code>
- <code title="get /v1/organizations/invites/{invite_id}">client.beta.organization.invites.<a href="./src/anthropic/resources/beta/organization/invites.py">retrieve</a>(invite_id) -> <a href="./src/anthropic/types/beta/organization/beta_organization_invite.py">BetaOrganizationInvite</a></code>
- <code title="get /v1/organizations/invites">client.beta.organization.invites.<a href="./src/anthropic/resources/beta/organization/invites.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/invite_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_organization_invite.py">SyncPage[BetaOrganizationInvite]</a></code>
- <code title="delete /v1/organizations/invites/{invite_id}">client.beta.organization.invites.<a href="./src/anthropic/resources/beta/organization/invites.py">delete</a>(invite_id) -> <a href="./src/anthropic/types/beta/organization/invite_delete_response.py">InviteDeleteResponse</a></code>

### ServiceAccounts

Types:

```python
from anthropic.types.beta.organization import BetaServiceAccount, BetaServiceAccountWorkspaceMember
```

Methods:

- <code title="post /v1/organizations/service_accounts">client.beta.organization.service_accounts.<a href="./src/anthropic/resources/beta/organization/service_accounts/service_accounts.py">create</a>(\*\*<a href="src/anthropic/types/beta/organization/service_account_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_service_account.py">BetaServiceAccount</a></code>
- <code title="get /v1/organizations/service_accounts/{service_account_id}">client.beta.organization.service_accounts.<a href="./src/anthropic/resources/beta/organization/service_accounts/service_accounts.py">retrieve</a>(service_account_id) -> <a href="./src/anthropic/types/beta/organization/beta_service_account.py">BetaServiceAccount</a></code>
- <code title="post /v1/organizations/service_accounts/{service_account_id}">client.beta.organization.service_accounts.<a href="./src/anthropic/resources/beta/organization/service_accounts/service_accounts.py">update</a>(service_account_id, \*\*<a href="src/anthropic/types/beta/organization/service_account_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_service_account.py">BetaServiceAccount</a></code>
- <code title="get /v1/organizations/service_accounts">client.beta.organization.service_accounts.<a href="./src/anthropic/resources/beta/organization/service_accounts/service_accounts.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/service_account_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_service_account.py">SyncPageCursor[BetaServiceAccount]</a></code>
- <code title="post /v1/organizations/service_accounts/{service_account_id}/archive">client.beta.organization.service_accounts.<a href="./src/anthropic/resources/beta/organization/service_accounts/service_accounts.py">archive</a>(service_account_id) -> <a href="./src/anthropic/types/beta/organization/beta_service_account.py">BetaServiceAccount</a></code>

#### Workspaces

Types:

```python
from anthropic.types.beta.organization.service_accounts import WorkspaceRemoveResponse
```

Methods:

- <code title="get /v1/organizations/service_accounts/{service_account_id}/workspaces">client.beta.organization.service_accounts.workspaces.<a href="./src/anthropic/resources/beta/organization/service_accounts/workspaces.py">list</a>(service_account_id, \*\*<a href="src/anthropic/types/beta/organization/service_accounts/workspace_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_service_account_workspace_member.py">SyncPageCursor[BetaServiceAccountWorkspaceMember]</a></code>
- <code title="post /v1/organizations/service_accounts/{service_account_id}/workspaces">client.beta.organization.service_accounts.workspaces.<a href="./src/anthropic/resources/beta/organization/service_accounts/workspaces.py">add</a>(service_account_id, \*\*<a href="src/anthropic/types/beta/organization/service_accounts/workspace_add_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_service_account_workspace_member.py">BetaServiceAccountWorkspaceMember</a></code>
- <code title="delete /v1/organizations/service_accounts/{service_account_id}/workspaces/{workspace_id}">client.beta.organization.service_accounts.workspaces.<a href="./src/anthropic/resources/beta/organization/service_accounts/workspaces.py">remove</a>(workspace_id, \*, service_account_id) -> <a href="./src/anthropic/types/beta/organization/service_accounts/workspace_remove_response.py">WorkspaceRemoveResponse</a></code>

### ExternalStorage

Types:

```python
from anthropic.types.beta.organization import (
    BetaActiveExternalStorageStatus,
    BetaAvailableExternalStorageStatus,
    BetaAWSExternalStorageConfig,
    BetaAWSExternalStorageConfigParam,
    BetaDeletedExternalStorage,
    BetaDrainingExternalStorageStatus,
    BetaExternalStorage,
    BetaExternalStorageFailedCheck,
    BetaExternalStorageInUseErrorDetails,
    BetaExternalStorageInWorkspacePolicyErrorDetails,
    BetaExternalStorageNotAvailableErrorDetails,
    BetaGCPExternalStorageConfig,
    BetaGCPExternalStorageConfigParam,
    BetaGrantRequiredErrorDetails,
    BetaInvalidStorageARNErrorDetails,
    BetaPendingConfigurationExternalStorageStatus,
    BetaProviderNotAllowedErrorDetails,
    BetaStorageAlreadyRegisteredErrorDetails,
    BetaStorageAttachLimitReachedErrorDetails,
    BetaStorageCapacityReachedErrorDetails,
    BetaStorageChangedConcurrentlyErrorDetails,
    BetaStorageNotAttachableErrorDetails,
    BetaStorageProfileStillRequiredErrorDetails,
    BetaStorageVerificationFailedErrorDetails,
    BetaUnsupportedRegionErrorDetails,
    BetaExternalStorageInUseError,
    BetaExternalStorageInWorkspacePolicyError,
    BetaExternalStorageNotAvailableError,
    BetaGrantRequiredError,
    BetaInvalidStorageARNError,
    BetaProviderNotAllowedError,
    BetaStorageAttachLimitReachedError,
    BetaStorageCapacityReachedError,
    BetaStorageNotAttachableError,
    BetaStorageProfileStillRequiredError,
    BetaStorageVerificationFailedError,
    BetaUnsupportedRegionError,
    BetaStorageAlreadyRegisteredError,
    BetaStorageChangedConcurrentlyError,
)
```

Methods:

- <code title="post /v1/organizations/external_storage">client.beta.organization.external_storage.<a href="./src/anthropic/resources/beta/organization/external_storage.py">create</a>(\*\*<a href="src/anthropic/types/beta/organization/external_storage_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_external_storage.py">BetaExternalStorage</a></code>
- <code title="get /v1/organizations/external_storage/{external_storage_id}">client.beta.organization.external_storage.<a href="./src/anthropic/resources/beta/organization/external_storage.py">retrieve</a>(external_storage_id) -> <a href="./src/anthropic/types/beta/organization/beta_external_storage.py">BetaExternalStorage</a></code>
- <code title="post /v1/organizations/external_storage/{external_storage_id}">client.beta.organization.external_storage.<a href="./src/anthropic/resources/beta/organization/external_storage.py">update</a>(external_storage_id, \*\*<a href="src/anthropic/types/beta/organization/external_storage_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_external_storage.py">BetaExternalStorage</a></code>
- <code title="get /v1/organizations/external_storage">client.beta.organization.external_storage.<a href="./src/anthropic/resources/beta/organization/external_storage.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/external_storage_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_external_storage.py">SyncPageCursor[BetaExternalStorage]</a></code>
- <code title="delete /v1/organizations/external_storage/{external_storage_id}">client.beta.organization.external_storage.<a href="./src/anthropic/resources/beta/organization/external_storage.py">delete</a>(external_storage_id) -> <a href="./src/anthropic/types/beta/organization/beta_deleted_external_storage.py">BetaDeletedExternalStorage</a></code>
- <code title="post /v1/organizations/external_storage/{external_storage_id}/activate">client.beta.organization.external_storage.<a href="./src/anthropic/resources/beta/organization/external_storage.py">activate</a>(external_storage_id) -> <a href="./src/anthropic/types/beta/organization/beta_external_storage.py">BetaExternalStorage</a></code>

### Providers

#### Google

##### Projects

###### DataControls

Types:

```python
from anthropic.types.beta.organization.providers.google.projects import (
    BetaGoogleManagedProjectBucketReferenceParam,
    BetaGoogleManagedProjectCMEKControl,
    BetaGoogleManagedProjectCMEKControlParams,
    BetaGoogleManagedProjectCMEKDisabled,
    BetaGoogleManagedProjectCMEKDisabledParams,
    BetaGoogleManagedProjectCMEKEnabled,
    BetaGoogleManagedProjectCMEKEnabledParams,
    BetaGoogleManagedProjectCMEKRegionActive,
    BetaGoogleManagedProjectCMEKRegionFailed,
    BetaGoogleManagedProjectCMEKRegionNotConfigured,
    BetaGoogleManagedProjectCMEKRegionPending,
    BetaGoogleManagedProjectCMEKRegionStatus,
    BetaGoogleManagedProjectCMEKRegionSuspended,
    BetaGoogleManagedProjectDataControls,
    BetaGoogleManagedProjectEffectiveBucket,
    BetaGoogleManagedProjectRetiredBucket,
    BetaGoogleManagedProjectRetiredKey,
    BetaGoogleManagedProjectStorageBucket,
    BetaGoogleManagedProjectStorageControl,
    BetaGoogleManagedProjectStorageControlParams,
    BetaGoogleManagedProjectStorageDisabled,
    BetaGoogleManagedProjectStorageDisabledParams,
    BetaGoogleManagedProjectStorageEnabled,
    BetaGoogleManagedProjectStorageEnabledParams,
    BetaGoogleManagedProjectStorageFailedCheck,
    BetaGoogleManagedProjectStorageRegionActive,
    BetaGoogleManagedProjectStorageRegionFailed,
    BetaGoogleManagedProjectStorageRegionNotConfigured,
    BetaGoogleManagedProjectStorageRegionPending,
    BetaGoogleManagedProjectStorageRegionStatus,
    BetaGoogleManagedProjectStorageRegionSuspended,
)
```

Methods:

- <code title="get /v1/organizations/providers/google/projects/{project_number}/data_controls">client.beta.organization.providers.google.projects.data_controls.<a href="./src/anthropic/resources/beta/organization/providers/google/projects/data_controls.py">retrieve</a>(project_number) -> <a href="./src/anthropic/types/beta/organization/providers/google/projects/beta_google_managed_project_data_controls.py">BetaGoogleManagedProjectDataControls</a></code>
- <code title="post /v1/organizations/providers/google/projects/{project_number}/data_controls">client.beta.organization.providers.google.projects.data_controls.<a href="./src/anthropic/resources/beta/organization/providers/google/projects/data_controls.py">update</a>(project_number, \*\*<a href="src/anthropic/types/beta/organization/providers/google/projects/data_control_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/providers/google/projects/beta_google_managed_project_data_controls.py">BetaGoogleManagedProjectDataControls</a></code>

### Users

Types:

```python
from anthropic.types.beta.organization import (
    BetaCannotSignOutManagedMemberErrorDetails,
    BetaCannotSignOutMembershipAdminErrorDetails,
    BetaCannotSignOutOwnerErrorDetails,
    BetaCannotSignOutPrimaryOwnerErrorDetails,
    BetaCannotSignOutPrivilegedMemberErrorDetails,
    BetaCannotSignOutSelfErrorDetails,
    BetaOrganizationUser,
    UserRemoveResponse,
    BetaCannotSignOutPrimaryOwnerError,
    BetaCannotSignOutSelfError,
    BetaCannotSignOutManagedMemberError,
    BetaCannotSignOutMembershipAdminError,
    BetaCannotSignOutOwnerError,
    BetaCannotSignOutPrivilegedMemberError,
)
```

Methods:

- <code title="get /v1/organizations/users/{user_id}">client.beta.organization.users.<a href="./src/anthropic/resources/beta/organization/users.py">retrieve</a>(user_id) -> <a href="./src/anthropic/types/beta/organization/beta_organization_user.py">BetaOrganizationUser</a></code>
- <code title="post /v1/organizations/users/{user_id}">client.beta.organization.users.<a href="./src/anthropic/resources/beta/organization/users.py">update</a>(user_id, \*\*<a href="src/anthropic/types/beta/organization/user_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_organization_user.py">BetaOrganizationUser</a></code>
- <code title="get /v1/organizations/users">client.beta.organization.users.<a href="./src/anthropic/resources/beta/organization/users.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/user_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_organization_user.py">SyncPage[BetaOrganizationUser]</a></code>
- <code title="delete /v1/organizations/users/{user_id}">client.beta.organization.users.<a href="./src/anthropic/resources/beta/organization/users.py">remove</a>(user_id) -> <a href="./src/anthropic/types/beta/organization/user_remove_response.py">UserRemoveResponse</a></code>
- <code title="post /v1/organizations/users/{user_id}/sign_out">client.beta.organization.users.<a href="./src/anthropic/resources/beta/organization/users.py">sign_out</a>(user_id) -> <a href="./src/anthropic/types/beta/organization/beta_organization_user.py">BetaOrganizationUser</a></code>

### Workspaces

Types:

```python
from anthropic.types.beta.organization import (
    BetaAllowedInferenceGeo,
    BetaAnthropicHumanReview,
    BetaAnthropicHumanReviewParam,
    BetaDataResidency,
    BetaDataResidencyCreateConfigParam,
    BetaDataResidencyUpdateConfigParam,
    BetaExternalStorageMember,
    BetaExternalStorageMemberParam,
    BetaHumanReviewOnWithExternalStorageErrorDetails,
    BetaInferenceDataPrivacy,
    BetaInferenceDataPrivacyCreateParam,
    BetaInferenceDataPrivacyUpdateParam,
    BetaInternalStorage,
    BetaInternalStorageParam,
    BetaNoBillingWorkspaceRole,
    BetaNoStorage,
    BetaNoStorageParam,
    BetaStorageMember,
    BetaStorageMemberParam,
    BetaTranscriptsStorageRequiredErrorDetails,
    BetaWorkspace,
    BetaWorkspaceChangedConcurrentlyErrorDetails,
    BetaWorkspaceChangedConcurrentlyField,
    BetaWorkspaceMember,
    BetaWorkspaceRole,
    BetaHumanReviewOnWithExternalStorageError,
    BetaTranscriptsStorageRequiredError,
    BetaWorkspaceChangedConcurrentlyError,
)
```

Methods:

- <code title="post /v1/organizations/workspaces">client.beta.organization.workspaces.<a href="./src/anthropic/resources/beta/organization/workspaces/workspaces.py">create</a>(\*\*<a href="src/anthropic/types/beta/organization/workspace_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_workspace.py">BetaWorkspace</a></code>
- <code title="get /v1/organizations/workspaces/{workspace_id}">client.beta.organization.workspaces.<a href="./src/anthropic/resources/beta/organization/workspaces/workspaces.py">retrieve</a>(workspace_id) -> <a href="./src/anthropic/types/beta/organization/beta_workspace.py">BetaWorkspace</a></code>
- <code title="post /v1/organizations/workspaces/{workspace_id}">client.beta.organization.workspaces.<a href="./src/anthropic/resources/beta/organization/workspaces/workspaces.py">update</a>(workspace_id, \*\*<a href="src/anthropic/types/beta/organization/workspace_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_workspace.py">BetaWorkspace</a></code>
- <code title="get /v1/organizations/workspaces">client.beta.organization.workspaces.<a href="./src/anthropic/resources/beta/organization/workspaces/workspaces.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/workspace_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_workspace.py">SyncPage[BetaWorkspace]</a></code>
- <code title="post /v1/organizations/workspaces/{workspace_id}/archive">client.beta.organization.workspaces.<a href="./src/anthropic/resources/beta/organization/workspaces/workspaces.py">archive</a>(workspace_id) -> <a href="./src/anthropic/types/beta/organization/beta_workspace.py">BetaWorkspace</a></code>

#### RateLimits

Types:

```python
from anthropic.types.beta.organization.workspaces import (
    BetaWorkspaceRateLimit,
    BetaWorkspaceRateLimitOrganizationSource,
    BetaWorkspaceRateLimitType,
    BetaWorkspaceRateLimitUpdateValueParam,
    BetaWorkspaceRateLimitValue,
    BetaWorkspaceRateLimitWorkspaceSource,
)
```

Methods:

- <code title="post /v1/organizations/workspaces/{workspace_id}/rate_limits/{rate_limit_id}">client.beta.organization.workspaces.rate_limits.<a href="./src/anthropic/resources/beta/organization/workspaces/rate_limits.py">update</a>(rate_limit_id, \*, workspace_id, \*\*<a href="src/anthropic/types/beta/organization/workspaces/rate_limit_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/workspaces/beta_workspace_rate_limit.py">BetaWorkspaceRateLimit</a></code>
- <code title="get /v1/organizations/workspaces/{workspace_id}/rate_limits">client.beta.organization.workspaces.rate_limits.<a href="./src/anthropic/resources/beta/organization/workspaces/rate_limits.py">list</a>(workspace_id, \*\*<a href="src/anthropic/types/beta/organization/workspaces/rate_limit_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/workspaces/beta_workspace_rate_limit.py">SyncPageCursor[BetaWorkspaceRateLimit]</a></code>

#### Members

Types:

```python
from anthropic.types.beta.organization.workspaces import MemberRemoveResponse
```

Methods:

- <code title="get /v1/organizations/workspaces/{workspace_id}/members/{user_id}">client.beta.organization.workspaces.members.<a href="./src/anthropic/resources/beta/organization/workspaces/members.py">retrieve</a>(user_id, \*, workspace_id) -> <a href="./src/anthropic/types/beta/organization/beta_workspace_member.py">BetaWorkspaceMember</a></code>
- <code title="post /v1/organizations/workspaces/{workspace_id}/members/{user_id}">client.beta.organization.workspaces.members.<a href="./src/anthropic/resources/beta/organization/workspaces/members.py">update</a>(user_id, \*, workspace_id, \*\*<a href="src/anthropic/types/beta/organization/workspaces/member_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_workspace_member.py">BetaWorkspaceMember</a></code>
- <code title="get /v1/organizations/workspaces/{workspace_id}/members">client.beta.organization.workspaces.members.<a href="./src/anthropic/resources/beta/organization/workspaces/members.py">list</a>(workspace_id, \*\*<a href="src/anthropic/types/beta/organization/workspaces/member_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_workspace_member.py">SyncPage[BetaWorkspaceMember]</a></code>
- <code title="post /v1/organizations/workspaces/{workspace_id}/members">client.beta.organization.workspaces.members.<a href="./src/anthropic/resources/beta/organization/workspaces/members.py">add</a>(workspace_id, \*\*<a href="src/anthropic/types/beta/organization/workspaces/member_add_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_workspace_member.py">BetaWorkspaceMember</a></code>
- <code title="delete /v1/organizations/workspaces/{workspace_id}/members/{user_id}">client.beta.organization.workspaces.members.<a href="./src/anthropic/resources/beta/organization/workspaces/members.py">remove</a>(user_id, \*, workspace_id) -> <a href="./src/anthropic/types/beta/organization/workspaces/member_remove_response.py">MemberRemoveResponse</a></code>

#### ServiceAccounts

Types:

```python
from anthropic.types.beta.organization.workspaces import ServiceAccountRemoveResponse
```

Methods:

- <code title="get /v1/organizations/workspaces/{workspace_id}/service_accounts/{service_account_id}">client.beta.organization.workspaces.service_accounts.<a href="./src/anthropic/resources/beta/organization/workspaces/service_accounts.py">retrieve</a>(service_account_id, \*, workspace_id) -> <a href="./src/anthropic/types/beta/organization/beta_service_account_workspace_member.py">BetaServiceAccountWorkspaceMember</a></code>
- <code title="post /v1/organizations/workspaces/{workspace_id}/service_accounts/{service_account_id}">client.beta.organization.workspaces.service_accounts.<a href="./src/anthropic/resources/beta/organization/workspaces/service_accounts.py">update</a>(service_account_id, \*, workspace_id, \*\*<a href="src/anthropic/types/beta/organization/workspaces/service_account_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_service_account_workspace_member.py">BetaServiceAccountWorkspaceMember</a></code>
- <code title="get /v1/organizations/workspaces/{workspace_id}/service_accounts">client.beta.organization.workspaces.service_accounts.<a href="./src/anthropic/resources/beta/organization/workspaces/service_accounts.py">list</a>(workspace_id, \*\*<a href="src/anthropic/types/beta/organization/workspaces/service_account_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_service_account_workspace_member.py">SyncPageCursor[BetaServiceAccountWorkspaceMember]</a></code>
- <code title="post /v1/organizations/workspaces/{workspace_id}/service_accounts">client.beta.organization.workspaces.service_accounts.<a href="./src/anthropic/resources/beta/organization/workspaces/service_accounts.py">add</a>(workspace_id, \*\*<a href="src/anthropic/types/beta/organization/workspaces/service_account_add_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_service_account_workspace_member.py">BetaServiceAccountWorkspaceMember</a></code>
- <code title="delete /v1/organizations/workspaces/{workspace_id}/service_accounts/{service_account_id}">client.beta.organization.workspaces.service_accounts.<a href="./src/anthropic/resources/beta/organization/workspaces/service_accounts.py">remove</a>(service_account_id, \*, workspace_id) -> <a href="./src/anthropic/types/beta/organization/workspaces/service_account_remove_response.py">ServiceAccountRemoveResponse</a></code>

### RateLimits

Types:

```python
from anthropic.types.beta.organization import (
    BetaOrganizationRateLimit,
    BetaOrganizationRateLimitBatchGroup,
    BetaOrganizationRateLimitFilesGroup,
    BetaOrganizationRateLimitModelGroup,
    BetaOrganizationRateLimitSkillsGroup,
    BetaOrganizationRateLimitTokenCountGroup,
    BetaOrganizationRateLimitValue,
    BetaOrganizationRateLimitWebSearchGroup,
)
```

Methods:

- <code title="get /v1/organizations/rate_limits">client.beta.organization.rate_limits.<a href="./src/anthropic/resources/beta/organization/rate_limits.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/rate_limit_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_organization_rate_limit.py">SyncPageCursor[BetaOrganizationRateLimit]</a></code>

### ComplianceSettings

Types:

```python
from anthropic.types.beta.organization import (
    BetaAccessTransparency,
    BetaComplianceSettings,
    BetaComplianceSettingsState,
    BetaComplianceSettingsStateDisabled,
    BetaComplianceSettingsStateDisabledParam,
    BetaComplianceSettingsStateEnabled,
    BetaComplianceSettingsStateEnabledParam,
    BetaComplianceSettingsStateParam,
)
```

Methods:

- <code title="get /v1/organizations/compliance_settings">client.beta.organization.compliance_settings.<a href="./src/anthropic/resources/beta/organization/compliance_settings.py">retrieve</a>() -> <a href="./src/anthropic/types/beta/organization/beta_compliance_settings.py">BetaComplianceSettings</a></code>
- <code title="post /v1/organizations/compliance_settings">client.beta.organization.compliance_settings.<a href="./src/anthropic/resources/beta/organization/compliance_settings.py">update</a>(\*\*<a href="src/anthropic/types/beta/organization/compliance_setting_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_compliance_settings.py">BetaComplianceSettings</a></code>

### IPAllowlist

Types:

```python
from anthropic.types.beta.organization import (
    BetaIPAllowlist,
    BetaIPAllowlistAdminAccess,
    BetaIPAllowlistAdminAccessAnyAddress,
    BetaIPAllowlistAdminAccessListedAddressesOnly,
    BetaIPAllowlistBusyErrorDetails,
    BetaIPAllowlistCannotRemoveLastRangeErrorDetails,
    BetaIPAllowlistChangesDisabledErrorDetails,
    BetaIPAllowlistDuplicateRangeErrorDetails,
    BetaIPAllowlistEnforcement,
    BetaIPAllowlistEnforcementDisabled,
    BetaIPAllowlistEnforcementEnabled,
    BetaIPAllowlistRangeTooBroadErrorDetails,
    BetaIPAllowlistTooManyChangesErrorDetails,
    BetaIPAllowlistTooManyRangesErrorDetails,
    BetaIPAllowlistVersionMismatchErrorDetails,
    BetaIPAllowlistWouldLockOutErrorDetails,
    BetaIPAllowlistCannotRemoveLastRangeError,
    BetaIPAllowlistDuplicateRangeError,
    BetaIPAllowlistRangeTooBroadError,
    BetaIPAllowlistTooManyChangesError,
    BetaIPAllowlistTooManyRangesError,
    BetaIPAllowlistWouldLockOutError,
    BetaIPAllowlistChangesDisabledError,
    BetaIPAllowlistBusyError,
    BetaIPAllowlistVersionMismatchError,
)
```

Methods:

- <code title="get /v1/organizations/ip_allowlist">client.beta.organization.ip_allowlist.<a href="./src/anthropic/resources/beta/organization/ip_allowlist.py">retrieve</a>() -> <a href="./src/anthropic/types/beta/organization/beta_ip_allowlist.py">BetaIPAllowlist</a></code>
- <code title="post /v1/organizations/ip_allowlist">client.beta.organization.ip_allowlist.<a href="./src/anthropic/resources/beta/organization/ip_allowlist.py">update</a>(\*\*<a href="src/anthropic/types/beta/organization/ip_allowlist_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_ip_allowlist.py">BetaIPAllowlist</a></code>

### Analytics

Types:

```python
from anthropic.types.beta.organization import (
    BetaAnalyticsActor,
    BetaAnalyticsActorType,
    BetaAnalyticsAPIActor,
    BetaAnalyticsArtifactActivity,
    BetaAnalyticsArtifactGroupBy,
    BetaAnalyticsChatCoworkUnifiedChatMetrics,
    BetaAnalyticsChatCoworkUnifiedMetrics,
    BetaAnalyticsChatCoworkUnifiedSessionsMetrics,
    BetaAnalyticsChatMetrics,
    BetaAnalyticsClaudeCodeMetrics,
    BetaAnalyticsClaudeTagCategory,
    BetaAnalyticsClaudeTagMetrics,
    BetaAnalyticsConnectorActivity,
    BetaAnalyticsConnectorChatCoworkUnifiedChatMetrics,
    BetaAnalyticsConnectorChatCoworkUnifiedMetrics,
    BetaAnalyticsConnectorChatCoworkUnifiedSessionsMetrics,
    BetaAnalyticsConnectorChatMetrics,
    BetaAnalyticsConnectorClaudeCodeMetrics,
    BetaAnalyticsConnectorCoworkMetrics,
    BetaAnalyticsConnectorGroupBy,
    BetaAnalyticsConnectorOfficeMetrics,
    BetaAnalyticsConnectorOfficeProductMetrics,
    BetaAnalyticsContextWindow,
    BetaAnalyticsCoreCodeMetrics,
    BetaAnalyticsCostBucketedResult,
    BetaAnalyticsCostReportTimeBucket,
    BetaAnalyticsCostType,
    BetaAnalyticsCostUsersItem,
    BetaAnalyticsCoworkMetrics,
    BetaAnalyticsDesignMetrics,
    BetaAnalyticsFederatedActor,
    BetaAnalyticsFederatedActorAWSProvider,
    BetaAnalyticsFederatedActorAzureProvider,
    BetaAnalyticsFederatedActorGCPProvider,
    BetaAnalyticsFederatedActorOIDCProvider,
    BetaAnalyticsFederatedActorProvider,
    BetaAnalyticsGroupedCostType,
    BetaAnalyticsInferenceGeoFilter,
    BetaAnalyticsLinesOfCode,
    BetaAnalyticsOfficeMetrics,
    BetaAnalyticsOfficeProductMetrics,
    BetaAnalyticsOrder,
    BetaAnalyticsPluginActivity,
    BetaAnalyticsPluginChatCoworkUnifiedMetrics,
    BetaAnalyticsPluginClaudeCodeMetrics,
    BetaAnalyticsPluginCoworkMetrics,
    BetaAnalyticsPluginGroupBy,
    BetaAnalyticsProductFilter,
    BetaAnalyticsProjectActivity,
    BetaAnalyticsProjectCreatorActor,
    BetaAnalyticsProjectGroupBy,
    BetaAnalyticsReportUserActor,
    BetaAnalyticsScienceMetrics,
    BetaAnalyticsServerToolUse,
    BetaAnalyticsServiceAccountActor,
    BetaAnalyticsServiceTier,
    BetaAnalyticsSessionProjectActivity,
    BetaAnalyticsSessionProjectGroupBy,
    BetaAnalyticsSessionProjectStatus,
    BetaAnalyticsSingleDayActivitySummary,
    BetaAnalyticsSkillActivity,
    BetaAnalyticsSkillChatCoworkUnifiedChatMetrics,
    BetaAnalyticsSkillChatCoworkUnifiedMetrics,
    BetaAnalyticsSkillChatCoworkUnifiedSessionsMetrics,
    BetaAnalyticsSkillChatMetrics,
    BetaAnalyticsSkillClaudeCodeMetrics,
    BetaAnalyticsSkillCoworkMetrics,
    BetaAnalyticsSkillGroupBy,
    BetaAnalyticsSkillOfficeMetrics,
    BetaAnalyticsSkillOfficeProductMetrics,
    BetaAnalyticsSpeed,
    BetaAnalyticsTimeBucketWidth,
    BetaAnalyticsTokenType,
    BetaAnalyticsToolActionCounts,
    BetaAnalyticsToolActions,
    BetaAnalyticsUsageBucketedResult,
    BetaAnalyticsUsageCostInferenceGeo,
    BetaAnalyticsUsageCostProductFilter,
    BetaAnalyticsUsageCostSortOrder,
    BetaAnalyticsUsageReportTimeBucket,
    BetaAnalyticsUsageUsersItem,
    BetaAnalyticsUser,
    BetaAnalyticsUserActivity,
    BetaAnalyticsUserActor,
    BetaAnalyticsUserGroupBy,
)
```

#### Summaries

Methods:

- <code title="get /v1/organizations/analytics/summaries">client.beta.organization.analytics.summaries.<a href="./src/anthropic/resources/beta/organization/analytics/summaries.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/analytics/summary_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_analytics_single_day_activity_summary.py">SyncPageCursor[BetaAnalyticsSingleDayActivitySummary]</a></code>

#### Users

Methods:

- <code title="get /v1/organizations/analytics/users">client.beta.organization.analytics.users.<a href="./src/anthropic/resources/beta/organization/analytics/users.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/analytics/user_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_analytics_user_activity.py">SyncPageCursor[BetaAnalyticsUserActivity]</a></code>

#### Apps

##### Chat

###### Projects

Methods:

- <code title="get /v1/organizations/analytics/apps/chat/projects">client.beta.organization.analytics.apps.chat.projects.<a href="./src/anthropic/resources/beta/organization/analytics/apps/chat/projects.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/analytics/apps/chat/project_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_analytics_project_activity.py">SyncPageCursor[BetaAnalyticsProjectActivity]</a></code>

#### Projects

Methods:

- <code title="get /v1/organizations/analytics/projects">client.beta.organization.analytics.projects.<a href="./src/anthropic/resources/beta/organization/analytics/projects.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/analytics/project_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_analytics_session_project_activity.py">SyncPageCursor[BetaAnalyticsSessionProjectActivity]</a></code>

#### Connectors

Methods:

- <code title="get /v1/organizations/analytics/connectors">client.beta.organization.analytics.connectors.<a href="./src/anthropic/resources/beta/organization/analytics/connectors.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/analytics/connector_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_analytics_connector_activity.py">SyncPageCursor[BetaAnalyticsConnectorActivity]</a></code>

#### Plugins

Methods:

- <code title="get /v1/organizations/analytics/plugins">client.beta.organization.analytics.plugins.<a href="./src/anthropic/resources/beta/organization/analytics/plugins.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/analytics/plugin_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_analytics_plugin_activity.py">SyncPageCursor[BetaAnalyticsPluginActivity]</a></code>

#### Skills

Methods:

- <code title="get /v1/organizations/analytics/skills">client.beta.organization.analytics.skills.<a href="./src/anthropic/resources/beta/organization/analytics/skills.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/analytics/skill_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_analytics_skill_activity.py">SyncPageCursor[BetaAnalyticsSkillActivity]</a></code>

#### Artifacts

Methods:

- <code title="get /v1/organizations/analytics/artifacts">client.beta.organization.analytics.artifacts.<a href="./src/anthropic/resources/beta/organization/analytics/artifacts.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/analytics/artifact_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_analytics_artifact_activity.py">SyncPageCursor[BetaAnalyticsArtifactActivity]</a></code>

#### Usage

Types:

```python
from anthropic.types.beta.organization.analytics import (
    BetaAnalyticsUsageGroup,
    BetaAnalyticsUsageGroupBy,
    BetaAnalyticsUsageItem,
    BetaAnalyticsUsageMetrics,
    BetaAnalyticsUsageOrderBy,
)
```

Methods:

- <code title="get /v1/organizations/analytics/usage">client.beta.organization.analytics.usage.<a href="./src/anthropic/resources/beta/organization/analytics/usage.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/analytics/usage_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/analytics/beta_analytics_usage_item.py">SyncReportPageCursor[BetaAnalyticsUsageItem]</a></code>

#### Cost

Types:

```python
from anthropic.types.beta.organization.analytics import (
    BetaAnalyticsCostGroup,
    BetaAnalyticsCostGroupBy,
    BetaAnalyticsCostItem,
    BetaAnalyticsCostMetrics,
    BetaAnalyticsCostOrderBy,
)
```

Methods:

- <code title="get /v1/organizations/analytics/cost">client.beta.organization.analytics.cost.<a href="./src/anthropic/resources/beta/organization/analytics/cost.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/analytics/cost_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/analytics/beta_analytics_cost_item.py">SyncReportPageCursor[BetaAnalyticsCostItem]</a></code>

#### UsageReport

Methods:

- <code title="get /v1/organizations/analytics/usage_report">client.beta.organization.analytics.usage_report.<a href="./src/anthropic/resources/beta/organization/analytics/usage_report.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/analytics/usage_report_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_analytics_usage_report_time_bucket.py">SyncReportPageCursor[BetaAnalyticsUsageReportTimeBucket]</a></code>

#### UserUsageReport

Methods:

- <code title="get /v1/organizations/analytics/user_usage_report">client.beta.organization.analytics.user_usage_report.<a href="./src/anthropic/resources/beta/organization/analytics/user_usage_report.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/analytics/user_usage_report_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_analytics_usage_users_item.py">SyncReportPageCursor[BetaAnalyticsUsageUsersItem]</a></code>

#### CostReport

Methods:

- <code title="get /v1/organizations/analytics/cost_report">client.beta.organization.analytics.cost_report.<a href="./src/anthropic/resources/beta/organization/analytics/cost_report.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/analytics/cost_report_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_analytics_cost_report_time_bucket.py">SyncReportPageCursor[BetaAnalyticsCostReportTimeBucket]</a></code>

#### UserCostReport

Methods:

- <code title="get /v1/organizations/analytics/user_cost_report">client.beta.organization.analytics.user_cost_report.<a href="./src/anthropic/resources/beta/organization/analytics/user_cost_report.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/analytics/user_cost_report_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_analytics_cost_users_item.py">SyncReportPageCursor[BetaAnalyticsCostUsersItem]</a></code>

### SpendLimits

Types:

```python
from anthropic.types.beta.organization import (
    BetaSpendLimit,
    BetaSpendLimitAutoRaise,
    BetaSpendLimitAutoRaiseRevertsTo,
    BetaSpendLimitAutoRaiseRevertsToAmount,
    BetaSpendLimitAutoRaiseRevertsToInherited,
    BetaSpendLimitOrganizationScope,
    BetaSpendLimitOrganizationScopeParam,
    BetaSpendLimitOrganizationServiceScope,
    BetaSpendLimitPeriod,
    BetaSpendLimitRBACGroupScope,
    BetaSpendLimitScopedAPIKeyActor,
    BetaSpendLimitSeatTierScope,
    BetaSpendLimitUsageTierScope,
    BetaSpendLimitUserActor,
    BetaSpendLimitUserScope,
    BetaSpendLimitUserScopeParam,
    BetaSpendLimitWorkspaceScope,
    BetaSpendLimitWorkspaceScopeParam,
    BetaSpendLimitsAdminAPIWritesNotEnabledErrorDetails,
    BetaSpendSummary,
    SpendLimitDeleteResponse,
    BetaSpendLimitsAdminAPIWritesNotEnabledError,
)
```

Methods:

- <code title="get /v1/organizations/spend_limits/{spend_limit_id}">client.beta.organization.spend_limits.<a href="./src/anthropic/resources/beta/organization/spend_limits/spend_limits.py">retrieve</a>(spend_limit_id) -> <a href="./src/anthropic/types/beta/organization/beta_spend_limit.py">BetaSpendLimit</a></code>
- <code title="get /v1/organizations/spend_limits">client.beta.organization.spend_limits.<a href="./src/anthropic/resources/beta/organization/spend_limits/spend_limits.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/spend_limit_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_spend_limit.py">SyncPageCursor[BetaSpendLimit]</a></code>
- <code title="delete /v1/organizations/spend_limits/{spend_limit_id}">client.beta.organization.spend_limits.<a href="./src/anthropic/resources/beta/organization/spend_limits/spend_limits.py">delete</a>(spend_limit_id) -> <a href="./src/anthropic/types/beta/organization/spend_limit_delete_response.py">SpendLimitDeleteResponse</a></code>
- <code title="post /v1/organizations/spend_limits">client.beta.organization.spend_limits.<a href="./src/anthropic/resources/beta/organization/spend_limits/spend_limits.py">set</a>(\*\*<a href="src/anthropic/types/beta/organization/spend_limit_set_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_spend_limit.py">BetaSpendLimit</a></code>

#### Effective

Methods:

- <code title="get /v1/organizations/spend_limits/effective">client.beta.organization.spend_limits.effective.<a href="./src/anthropic/resources/beta/organization/spend_limits/effective.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/spend_limits/effective_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_spend_summary.py">SyncPageCursor[BetaSpendSummary]</a></code>

#### IncreaseRequests

Types:

```python
from anthropic.types.beta.organization.spend_limits import (
    BetaSpendLimitIncreaseRequest,
    BetaSpendLimitIncreaseRequestActor,
    BetaSpendLimitIncreaseRequestAutoApprovalResolution,
    BetaSpendLimitIncreaseRequestDecisionResolution,
    BetaSpendLimitIncreaseRequestResolution,
    BetaSpendLimitIncreaseRequestResolvedBy,
    BetaSpendLimitIncreaseRequestStatus,
    IncreaseRequestApproveResponse,
)
```

Methods:

- <code title="get /v1/organizations/spend_limit_increase_requests/{spend_limit_increase_request_id}">client.beta.organization.spend_limits.increase_requests.<a href="./src/anthropic/resources/beta/organization/spend_limits/increase_requests.py">retrieve</a>(spend_limit_increase_request_id) -> <a href="./src/anthropic/types/beta/organization/spend_limits/beta_spend_limit_increase_request.py">BetaSpendLimitIncreaseRequest</a></code>
- <code title="get /v1/organizations/spend_limit_increase_requests">client.beta.organization.spend_limits.increase_requests.<a href="./src/anthropic/resources/beta/organization/spend_limits/increase_requests.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/spend_limits/increase_request_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/spend_limits/beta_spend_limit_increase_request.py">SyncPageCursor[BetaSpendLimitIncreaseRequest]</a></code>
- <code title="post /v1/organizations/spend_limit_increase_requests/{spend_limit_increase_request_id}/approve">client.beta.organization.spend_limits.increase_requests.<a href="./src/anthropic/resources/beta/organization/spend_limits/increase_requests.py">approve</a>(spend_limit_increase_request_id, \*\*<a href="src/anthropic/types/beta/organization/spend_limits/increase_request_approve_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/spend_limits/increase_request_approve_response.py">IncreaseRequestApproveResponse</a></code>
- <code title="post /v1/organizations/spend_limit_increase_requests/{spend_limit_increase_request_id}/deny">client.beta.organization.spend_limits.increase_requests.<a href="./src/anthropic/resources/beta/organization/spend_limits/increase_requests.py">deny</a>(spend_limit_increase_request_id, \*\*<a href="src/anthropic/types/beta/organization/spend_limits/increase_request_deny_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/spend_limits/beta_spend_limit_increase_request.py">BetaSpendLimitIncreaseRequest</a></code>

### RBACGroups

Types:

```python
from anthropic.types.beta.organization import (
    BetaDeletedRBACGroup,
    BetaRBACGroup,
    BetaRBACGroupNotFoundErrorDetails,
    BetaRBACGroupNotFoundError,
)
```

Methods:

- <code title="post /v1/organizations/rbac_groups">client.beta.organization.rbac_groups.<a href="./src/anthropic/resources/beta/organization/rbac_groups/rbac_groups.py">create</a>(\*\*<a href="src/anthropic/types/beta/organization/rbac_group_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_rbac_group.py">BetaRBACGroup</a></code>
- <code title="get /v1/organizations/rbac_groups/{rbac_group_id}">client.beta.organization.rbac_groups.<a href="./src/anthropic/resources/beta/organization/rbac_groups/rbac_groups.py">retrieve</a>(rbac_group_id) -> <a href="./src/anthropic/types/beta/organization/beta_rbac_group.py">BetaRBACGroup</a></code>
- <code title="post /v1/organizations/rbac_groups/{rbac_group_id}">client.beta.organization.rbac_groups.<a href="./src/anthropic/resources/beta/organization/rbac_groups/rbac_groups.py">update</a>(rbac_group_id, \*\*<a href="src/anthropic/types/beta/organization/rbac_group_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_rbac_group.py">BetaRBACGroup</a></code>
- <code title="get /v1/organizations/rbac_groups">client.beta.organization.rbac_groups.<a href="./src/anthropic/resources/beta/organization/rbac_groups/rbac_groups.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/rbac_group_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_rbac_group.py">SyncPageCursor[BetaRBACGroup]</a></code>
- <code title="delete /v1/organizations/rbac_groups/{rbac_group_id}">client.beta.organization.rbac_groups.<a href="./src/anthropic/resources/beta/organization/rbac_groups/rbac_groups.py">delete</a>(rbac_group_id) -> <a href="./src/anthropic/types/beta/organization/beta_deleted_rbac_group.py">BetaDeletedRBACGroup</a></code>

#### Members

Types:

```python
from anthropic.types.beta.organization.rbac_groups import (
    BetaDeletedRBACGroupMember,
    BetaRBACGroupMember,
)
```

Methods:

- <code title="get /v1/organizations/rbac_groups/{rbac_group_id}/members">client.beta.organization.rbac_groups.members.<a href="./src/anthropic/resources/beta/organization/rbac_groups/members.py">list</a>(rbac_group_id, \*\*<a href="src/anthropic/types/beta/organization/rbac_groups/member_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/rbac_groups/beta_rbac_group_member.py">SyncPageCursor[BetaRBACGroupMember]</a></code>
- <code title="post /v1/organizations/rbac_groups/{rbac_group_id}/members">client.beta.organization.rbac_groups.members.<a href="./src/anthropic/resources/beta/organization/rbac_groups/members.py">add</a>(rbac_group_id, \*\*<a href="src/anthropic/types/beta/organization/rbac_groups/member_add_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/rbac_groups/beta_rbac_group_member.py">BetaRBACGroupMember</a></code>
- <code title="delete /v1/organizations/rbac_groups/{rbac_group_id}/members/{user_id}">client.beta.organization.rbac_groups.members.<a href="./src/anthropic/resources/beta/organization/rbac_groups/members.py">remove</a>(user_id, \*, rbac_group_id) -> <a href="./src/anthropic/types/beta/organization/rbac_groups/beta_deleted_rbac_group_member.py">BetaDeletedRBACGroupMember</a></code>

### RBACRoles

Types:

```python
from anthropic.types.beta.organization import (
    BetaRBACRole,
    BetaRBACRoleSource,
    BetaRBACRoleSourceBuiltIn,
    BetaRBACRoleSourceCustom,
)
```

Methods:

- <code title="get /v1/organizations/rbac_roles/{rbac_role_id}">client.beta.organization.rbac_roles.<a href="./src/anthropic/resources/beta/organization/rbac_roles/rbac_roles.py">retrieve</a>(rbac_role_id) -> <a href="./src/anthropic/types/beta/organization/beta_rbac_role.py">BetaRBACRole</a></code>
- <code title="get /v1/organizations/rbac_roles">client.beta.organization.rbac_roles.<a href="./src/anthropic/resources/beta/organization/rbac_roles/rbac_roles.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/rbac_role_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_rbac_role.py">SyncPageCursor[BetaRBACRole]</a></code>

#### Permissions

Types:

```python
from anthropic.types.beta.organization.rbac_roles import (
    BetaRBACAllConnectorsPermissionResource,
    BetaRBACConnectorPermissionResource,
    BetaRBACConnectorScopePermissionResource,
    BetaRBACConnectorToolPermissionResource,
    BetaRBACOrganizationPermissionResource,
    BetaRBACRolePermission,
)
```

Methods:

- <code title="get /v1/organizations/rbac_roles/{rbac_role_id}/permissions">client.beta.organization.rbac_roles.permissions.<a href="./src/anthropic/resources/beta/organization/rbac_roles/permissions.py">list</a>(rbac_role_id, \*\*<a href="src/anthropic/types/beta/organization/rbac_roles/permission_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/rbac_roles/beta_rbac_role_permission.py">SyncPageCursor[BetaRBACRolePermission]</a></code>

### Plugins

Types:

```python
from anthropic.types.beta.organization import (
    BetaDeletedPlugin,
    BetaPlugin,
    BetaPluginActor,
    BetaPluginAPIActor,
    BetaPluginComponent,
    BetaPluginContentScan,
    BetaPluginInstallationPreference,
    BetaPluginInstallationTarget,
    BetaPluginOwner,
    BetaPluginOwnerOrganization,
    BetaPluginOwnerType,
    BetaPluginOwnerUser,
    BetaPluginReach,
    BetaPluginShareTarget,
    BetaPluginTargetOrganization,
    BetaPluginTargetOrganizationMember,
    BetaPluginTargetRBACGroup,
    BetaPluginUserActor,
)
```

Methods:

- <code title="post /v1/organizations/plugins">client.beta.organization.plugins.<a href="./src/anthropic/resources/beta/organization/plugins/plugins.py">create</a>(\*\*<a href="src/anthropic/types/beta/organization/plugin_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_plugin.py">BetaPlugin</a></code>
- <code title="get /v1/organizations/plugins/{plugin_id}">client.beta.organization.plugins.<a href="./src/anthropic/resources/beta/organization/plugins/plugins.py">retrieve</a>(plugin_id, \*\*<a href="src/anthropic/types/beta/organization/plugin_retrieve_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_plugin.py">BetaPlugin</a></code>
- <code title="post /v1/organizations/plugins/{plugin_id}">client.beta.organization.plugins.<a href="./src/anthropic/resources/beta/organization/plugins/plugins.py">update</a>(plugin_id, \*\*<a href="src/anthropic/types/beta/organization/plugin_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_plugin.py">BetaPlugin</a></code>
- <code title="get /v1/organizations/plugins">client.beta.organization.plugins.<a href="./src/anthropic/resources/beta/organization/plugins/plugins.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/plugin_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_plugin.py">SyncPageCursor[BetaPlugin]</a></code>
- <code title="delete /v1/organizations/plugins/{plugin_id}">client.beta.organization.plugins.<a href="./src/anthropic/resources/beta/organization/plugins/plugins.py">delete</a>(plugin_id) -> <a href="./src/anthropic/types/beta/organization/beta_deleted_plugin.py">BetaDeletedPlugin</a></code>

#### Versions

Types:

```python
from anthropic.types.beta.organization.plugins import BetaPluginVersion
```

Methods:

- <code title="post /v1/organizations/plugins/{plugin_id}/versions">client.beta.organization.plugins.versions.<a href="./src/anthropic/resources/beta/organization/plugins/versions.py">create</a>(plugin_id, \*\*<a href="src/anthropic/types/beta/organization/plugins/version_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/plugins/beta_plugin_version.py">BetaPluginVersion</a></code>
- <code title="get /v1/organizations/plugins/{plugin_id}/versions/{version}">client.beta.organization.plugins.versions.<a href="./src/anthropic/resources/beta/organization/plugins/versions.py">retrieve</a>(version, \*, plugin_id, \*\*<a href="src/anthropic/types/beta/organization/plugins/version_retrieve_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/plugins/beta_plugin_version.py">BetaPluginVersion</a></code>
- <code title="get /v1/organizations/plugins/{plugin_id}/versions">client.beta.organization.plugins.versions.<a href="./src/anthropic/resources/beta/organization/plugins/versions.py">list</a>(plugin_id, \*\*<a href="src/anthropic/types/beta/organization/plugins/version_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/plugins/beta_plugin_version.py">SyncPageCursor[BetaPluginVersion]</a></code>
- <code title="get /v1/organizations/plugins/{plugin_id}/versions/{version}/content">client.beta.organization.plugins.versions.<a href="./src/anthropic/resources/beta/organization/plugins/versions.py">download</a>(version, \*, plugin_id, \*\*<a href="src/anthropic/types/beta/organization/plugins/version_download_params.py">params</a>) -> BinaryAPIResponse</code>

#### InstallationSettings

Types:

```python
from anthropic.types.beta.organization.plugins import (
    BetaDeletedPluginInstallationSetting,
    BetaPluginInstallationSetting,
)
```

Methods:

- <code title="post /v1/organizations/plugins/{plugin_id}/installation_settings/{target}">client.beta.organization.plugins.installation_settings.<a href="./src/anthropic/resources/beta/organization/plugins/installation_settings.py">update</a>(target, \*, plugin_id, \*\*<a href="src/anthropic/types/beta/organization/plugins/installation_setting_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/plugins/beta_plugin_installation_setting.py">BetaPluginInstallationSetting</a></code>
- <code title="get /v1/organizations/plugins/{plugin_id}/installation_settings">client.beta.organization.plugins.installation_settings.<a href="./src/anthropic/resources/beta/organization/plugins/installation_settings.py">list</a>(plugin_id, \*\*<a href="src/anthropic/types/beta/organization/plugins/installation_setting_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/plugins/beta_plugin_installation_setting.py">SyncPageCursor[BetaPluginInstallationSetting]</a></code>
- <code title="delete /v1/organizations/plugins/{plugin_id}/installation_settings/{target}">client.beta.organization.plugins.installation_settings.<a href="./src/anthropic/resources/beta/organization/plugins/installation_settings.py">remove</a>(target, \*, plugin_id) -> <a href="./src/anthropic/types/beta/organization/plugins/beta_deleted_plugin_installation_setting.py">BetaDeletedPluginInstallationSetting</a></code>

#### Shares

Types:

```python
from anthropic.types.beta.organization.plugins import BetaPluginShare
```

Methods:

- <code title="get /v1/organizations/plugins/{plugin_id}/shares">client.beta.organization.plugins.shares.<a href="./src/anthropic/resources/beta/organization/plugins/shares.py">list</a>(plugin_id, \*\*<a href="src/anthropic/types/beta/organization/plugins/share_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/plugins/beta_plugin_share.py">SyncPageCursor[BetaPluginShare]</a></code>

### PluginMarketplaces

Types:

```python
from anthropic.types.beta.organization import (
    BetaPluginMarketplace,
    BetaPluginMarketplaceSource,
    BetaPluginMarketplaceValidationPluginErrorObject,
    BetaPluginMarketplaceValidationPluginWarning,
    BetaPluginMarketplaceValidationPluginWarnings,
    BetaPluginMarketplaceValidationReport,
    BetaPluginMarketplaceValidationPluginError,
)
```

Methods:

- <code title="get /v1/organizations/plugin_marketplaces/{marketplace_id}">client.beta.organization.plugin_marketplaces.<a href="./src/anthropic/resources/beta/organization/plugin_marketplaces.py">retrieve</a>(marketplace_id, \*\*<a href="src/anthropic/types/beta/organization/plugin_marketplace_retrieve_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_plugin_marketplace.py">BetaPluginMarketplace</a></code>
- <code title="post /v1/organizations/plugin_marketplaces/{marketplace_id}">client.beta.organization.plugin_marketplaces.<a href="./src/anthropic/resources/beta/organization/plugin_marketplaces.py">update</a>(marketplace_id, \*\*<a href="src/anthropic/types/beta/organization/plugin_marketplace_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_plugin_marketplace.py">BetaPluginMarketplace</a></code>
- <code title="get /v1/organizations/plugin_marketplaces">client.beta.organization.plugin_marketplaces.<a href="./src/anthropic/resources/beta/organization/plugin_marketplaces.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/plugin_marketplace_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_plugin_marketplace.py">SyncPageCursor[BetaPluginMarketplace]</a></code>
- <code title="post /v1/organizations/plugin_marketplaces/validate_archive">client.beta.organization.plugin_marketplaces.<a href="./src/anthropic/resources/beta/organization/plugin_marketplaces.py">validate_archive</a>(\*\*<a href="src/anthropic/types/beta/organization/plugin_marketplace_validate_archive_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_plugin_marketplace_validation_report.py">BetaPluginMarketplaceValidationReport</a></code>
- <code title="post /v1/organizations/plugin_marketplaces/validate_repository">client.beta.organization.plugin_marketplaces.<a href="./src/anthropic/resources/beta/organization/plugin_marketplaces.py">validate_repository</a>(\*\*<a href="src/anthropic/types/beta/organization/plugin_marketplace_validate_repository_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_plugin_marketplace_validation_report.py">BetaPluginMarketplaceValidationReport</a></code>

### Academy

#### Enrollments

Types:

```python
from anthropic.types.beta.organization.academy import (
    BetaAcademyEnrollment,
    BetaAcademyEnrollmentCompletedStatus,
    BetaAcademyEnrollmentEnrolledStatus,
    BetaAcademyEnrollmentInProgressStatus,
    BetaAcademyEnrollmentStatus,
    BetaAcademyEnrollmentUserActor,
    BetaAcademyEnrollmentWithdrawnStatus,
)
```

Methods:

- <code title="get /v1/organizations/academy/enrollments">client.beta.organization.academy.enrollments.<a href="./src/anthropic/resources/beta/organization/academy/enrollments.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/academy/enrollment_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/academy/beta_academy_enrollment.py">SyncPageCursor[BetaAcademyEnrollment]</a></code>

### Connectors

Types:

```python
from anthropic.types.beta.organization import (
    BetaConnector,
    BetaConnectorAPIActor,
    BetaConnectorPreviouslyRemovedErrorDetails,
    BetaConnectorRequiresSetupErrorDetails,
    BetaConnectorSystemActor,
    BetaConnectorToolPolicy,
    BetaConnectorUnavailableErrorDetails,
    BetaConnectorUserActor,
    BetaDirectoryConnector,
    BetaTooManyConnectorsErrorDetails,
    BetaConnectorPreviouslyRemovedError,
    BetaConnectorRequiresSetupError,
    BetaConnectorUnavailableError,
    BetaTooManyConnectorsError,
)
```

Methods:

- <code title="get /v1/organizations/connectors/{connector_id}">client.beta.organization.connectors.<a href="./src/anthropic/resources/beta/organization/connectors/connectors.py">retrieve</a>(connector_id, \*\*<a href="src/anthropic/types/beta/organization/connector_retrieve_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_connector.py">BetaConnector</a></code>
- <code title="get /v1/organizations/connectors">client.beta.organization.connectors.<a href="./src/anthropic/resources/beta/organization/connectors/connectors.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/connector_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_connector.py">SyncPageCursor[BetaConnector]</a></code>

#### RBACRoles

Types:

```python
from anthropic.types.beta.organization.connectors import BetaConnectorRBACRole
```

Methods:

- <code title="get /v1/organizations/connectors/{connector_id}/rbac_roles">client.beta.organization.connectors.rbac_roles.<a href="./src/anthropic/resources/beta/organization/connectors/rbac_roles.py">list</a>(connector_id, \*\*<a href="src/anthropic/types/beta/organization/connectors/rbac_role_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/connectors/beta_connector_rbac_role.py">SyncPageCursor[BetaConnectorRBACRole]</a></code>

### ConnectorRequests

Types:

```python
from anthropic.types.beta.organization import (
    BetaConnectorRequest,
    BetaConnectorRequestApprovedErrorDetails,
    BetaConnectorRequestDeniedErrorDetails,
    BetaConnectorRequestResolvedBy,
    BetaConnectorRequestStatus,
    BetaTooManyConnectorRequestsErrorDetails,
    BetaConnectorRequestApprovedError,
    BetaConnectorRequestDeniedError,
    BetaTooManyConnectorRequestsError,
)
```

Methods:

- <code title="get /v1/organizations/connector_requests/{directory_connector_id}">client.beta.organization.connector_requests.<a href="./src/anthropic/resources/beta/organization/connector_requests/connector_requests.py">retrieve</a>(directory_connector_id, \*\*<a href="src/anthropic/types/beta/organization/connector_request_retrieve_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_connector_request.py">BetaConnectorRequest</a></code>
- <code title="get /v1/organizations/connector_requests">client.beta.organization.connector_requests.<a href="./src/anthropic/resources/beta/organization/connector_requests/connector_requests.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/connector_request_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_connector_request.py">SyncPageCursor[BetaConnectorRequest]</a></code>
- <code title="post /v1/organizations/connector_requests/{directory_connector_id}/approve">client.beta.organization.connector_requests.<a href="./src/anthropic/resources/beta/organization/connector_requests/connector_requests.py">approve</a>(directory_connector_id) -> <a href="./src/anthropic/types/beta/organization/beta_connector_request.py">BetaConnectorRequest</a></code>
- <code title="post /v1/organizations/connector_requests/{directory_connector_id}/deny">client.beta.organization.connector_requests.<a href="./src/anthropic/resources/beta/organization/connector_requests/connector_requests.py">deny</a>(directory_connector_id, \*\*<a href="src/anthropic/types/beta/organization/connector_request_deny_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_connector_request.py">BetaConnectorRequest</a></code>

#### Requesters

Types:

```python
from anthropic.types.beta.organization.connector_requests import BetaConnectorRequestRequester
```

Methods:

- <code title="get /v1/organizations/connector_requests/{directory_connector_id}/requesters">client.beta.organization.connector_requests.requesters.<a href="./src/anthropic/resources/beta/organization/connector_requests/requesters.py">list</a>(directory_connector_id, \*\*<a href="src/anthropic/types/beta/organization/connector_requests/requester_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/connector_requests/beta_connector_request_requester.py">SyncPageCursor[BetaConnectorRequestRequester]</a></code>

### ConnectorRequestBlocks

Types:

```python
from anthropic.types.beta.organization import (
    BetaBlockNotRecordedErrorDetails,
    BetaBlockNotRemovedErrorDetails,
    BetaConnectorRequestBlock,
    BetaDeletedConnectorRequestBlock,
    BetaBlockNotRecordedError,
    BetaBlockNotRemovedError,
)
```

Methods:

- <code title="get /v1/organizations/connector_request_blocks/{directory_connector_id}">client.beta.organization.connector_request_blocks.<a href="./src/anthropic/resources/beta/organization/connector_request_blocks.py">retrieve</a>(directory_connector_id, \*\*<a href="src/anthropic/types/beta/organization/connector_request_block_retrieve_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_connector_request_block.py">BetaConnectorRequestBlock</a></code>
- <code title="get /v1/organizations/connector_request_blocks">client.beta.organization.connector_request_blocks.<a href="./src/anthropic/resources/beta/organization/connector_request_blocks.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/connector_request_block_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_connector_request_block.py">SyncPageCursor[BetaConnectorRequestBlock]</a></code>
- <code title="delete /v1/organizations/connector_request_blocks/{directory_connector_id}">client.beta.organization.connector_request_blocks.<a href="./src/anthropic/resources/beta/organization/connector_request_blocks.py">delete</a>(directory_connector_id) -> <a href="./src/anthropic/types/beta/organization/beta_deleted_connector_request_block.py">BetaDeletedConnectorRequestBlock</a></code>
- <code title="post /v1/organizations/connector_request_blocks/{directory_connector_id}">client.beta.organization.connector_request_blocks.<a href="./src/anthropic/resources/beta/organization/connector_request_blocks.py">set</a>(directory_connector_id) -> <a href="./src/anthropic/types/beta/organization/beta_connector_request_block.py">BetaConnectorRequestBlock</a></code>

### TelemetryDestinations

Types:

```python
from anthropic.types.beta.organization import (
    BetaDeletedTelemetryDestination,
    BetaTelemetryDestination,
    BetaTelemetryDestinationContentMode,
    BetaTelemetryDestinationDeliveryHealth,
    BetaTelemetryDestinationDisabledReason,
    BetaTelemetryDestinationDisabledReasonCaller,
    BetaTelemetryDestinationDisabledReasonInvalidAddress,
    BetaTelemetryDestinationDisabledReasonRedirect,
    BetaTelemetryDestinationDisabledReasonSustainedFailure,
    BetaTelemetryDestinationSignalDeliveryHealth,
    BetaTelemetryDestinationState,
    BetaTelemetryDestinationStateDisabled,
    BetaTelemetryDestinationStateDisabledParams,
    BetaTelemetryDestinationStateEnabled,
    BetaTelemetryDestinationStateEnabledParams,
    BetaTelemetryDestinationStateParams,
    BetaTelemetryDestinationTestFailure,
    BetaTelemetryDestinationTestResponse,
    BetaTelemetryDestinationTestResult,
    BetaTelemetryDestinationTestSuccess,
    BetaTelemetryDestinationTraces,
    BetaTelemetryDestinationTracesParams,
    BetaTelemetryDestinationWorkspaces,
    BetaTelemetryDestinationWorkspacesAll,
    BetaTelemetryDestinationWorkspacesAllParams,
    BetaTelemetryDestinationWorkspacesExclude,
    BetaTelemetryDestinationWorkspacesExcludeParams,
    BetaTelemetryDestinationWorkspacesInclude,
    BetaTelemetryDestinationWorkspacesIncludeParams,
    BetaTelemetryDestinationWorkspacesParams,
)
```

Methods:

- <code title="post /v1/organizations/telemetry_destinations">client.beta.organization.telemetry_destinations.<a href="./src/anthropic/resources/beta/organization/telemetry_destinations/telemetry_destinations.py">create</a>(\*\*<a href="src/anthropic/types/beta/organization/telemetry_destination_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_telemetry_destination.py">BetaTelemetryDestination</a></code>
- <code title="get /v1/organizations/telemetry_destinations/{destination_id}">client.beta.organization.telemetry_destinations.<a href="./src/anthropic/resources/beta/organization/telemetry_destinations/telemetry_destinations.py">retrieve</a>(destination_id) -> <a href="./src/anthropic/types/beta/organization/beta_telemetry_destination.py">BetaTelemetryDestination</a></code>
- <code title="post /v1/organizations/telemetry_destinations/{destination_id}">client.beta.organization.telemetry_destinations.<a href="./src/anthropic/resources/beta/organization/telemetry_destinations/telemetry_destinations.py">update</a>(destination_id, \*\*<a href="src/anthropic/types/beta/organization/telemetry_destination_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_telemetry_destination.py">BetaTelemetryDestination</a></code>
- <code title="get /v1/organizations/telemetry_destinations">client.beta.organization.telemetry_destinations.<a href="./src/anthropic/resources/beta/organization/telemetry_destinations/telemetry_destinations.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/telemetry_destination_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_telemetry_destination.py">SyncPageCursor[BetaTelemetryDestination]</a></code>
- <code title="delete /v1/organizations/telemetry_destinations/{destination_id}">client.beta.organization.telemetry_destinations.<a href="./src/anthropic/resources/beta/organization/telemetry_destinations/telemetry_destinations.py">delete</a>(destination_id) -> <a href="./src/anthropic/types/beta/organization/beta_deleted_telemetry_destination.py">BetaDeletedTelemetryDestination</a></code>
- <code title="post /v1/organizations/telemetry_destinations/{destination_id}/test">client.beta.organization.telemetry_destinations.<a href="./src/anthropic/resources/beta/organization/telemetry_destinations/telemetry_destinations.py">test</a>(destination_id) -> <a href="./src/anthropic/types/beta/organization/beta_telemetry_destination_test_response.py">BetaTelemetryDestinationTestResponse</a></code>

#### Workspaces

Types:

```python
from anthropic.types.beta.organization.telemetry_destinations import (
    BetaDeletedTelemetryDestinationWorkspace,
    BetaTelemetryDestinationWorkspace,
)
```

Methods:

- <code title="get /v1/organizations/telemetry_destinations/{destination_id}/workspaces">client.beta.organization.telemetry_destinations.workspaces.<a href="./src/anthropic/resources/beta/organization/telemetry_destinations/workspaces.py">list</a>(destination_id, \*\*<a href="src/anthropic/types/beta/organization/telemetry_destinations/workspace_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/telemetry_destinations/beta_telemetry_destination_workspace.py">SyncPageCursor[BetaTelemetryDestinationWorkspace]</a></code>
- <code title="post /v1/organizations/telemetry_destinations/{destination_id}/workspaces/{workspace_id}">client.beta.organization.telemetry_destinations.workspaces.<a href="./src/anthropic/resources/beta/organization/telemetry_destinations/workspaces.py">add</a>(workspace_id, \*, destination_id) -> <a href="./src/anthropic/types/beta/organization/telemetry_destinations/beta_telemetry_destination_workspace.py">BetaTelemetryDestinationWorkspace</a></code>
- <code title="delete /v1/organizations/telemetry_destinations/{destination_id}/workspaces/{workspace_id}">client.beta.organization.telemetry_destinations.workspaces.<a href="./src/anthropic/resources/beta/organization/telemetry_destinations/workspaces.py">remove</a>(workspace_id, \*, destination_id) -> <a href="./src/anthropic/types/beta/organization/telemetry_destinations/beta_deleted_telemetry_destination_workspace.py">BetaDeletedTelemetryDestinationWorkspace</a></code>

### Webhooks

Types:

```python
from anthropic.types.beta.organization import (
    BetaDeletedOrganizationWebhookEndpoint,
    BetaNewOrganizationWebhookEndpoint,
    BetaOrganizationWebhookEndpoint,
    BetaOrganizationWebhookEndpointSigningSecret,
    BetaOrganizationWebhookEndpointState,
)
```

Methods:

- <code title="post /v1/organizations/webhooks">client.beta.organization.webhooks.<a href="./src/anthropic/resources/beta/organization/webhooks.py">create</a>(\*\*<a href="src/anthropic/types/beta/organization/webhook_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_new_organization_webhook_endpoint.py">BetaNewOrganizationWebhookEndpoint</a></code>
- <code title="get /v1/organizations/webhooks/{webhook_endpoint_id}">client.beta.organization.webhooks.<a href="./src/anthropic/resources/beta/organization/webhooks.py">retrieve</a>(webhook_endpoint_id) -> <a href="./src/anthropic/types/beta/organization/beta_organization_webhook_endpoint.py">BetaOrganizationWebhookEndpoint</a></code>
- <code title="post /v1/organizations/webhooks/{webhook_endpoint_id}">client.beta.organization.webhooks.<a href="./src/anthropic/resources/beta/organization/webhooks.py">update</a>(webhook_endpoint_id, \*\*<a href="src/anthropic/types/beta/organization/webhook_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_organization_webhook_endpoint.py">BetaOrganizationWebhookEndpoint</a></code>
- <code title="get /v1/organizations/webhooks">client.beta.organization.webhooks.<a href="./src/anthropic/resources/beta/organization/webhooks.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/webhook_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/beta_organization_webhook_endpoint.py">SyncPage[BetaOrganizationWebhookEndpoint]</a></code>
- <code title="delete /v1/organizations/webhooks/{webhook_endpoint_id}">client.beta.organization.webhooks.<a href="./src/anthropic/resources/beta/organization/webhooks.py">delete</a>(webhook_endpoint_id) -> <a href="./src/anthropic/types/beta/organization/beta_deleted_organization_webhook_endpoint.py">BetaDeletedOrganizationWebhookEndpoint</a></code>
- <code title="post /v1/organizations/webhooks/{webhook_endpoint_id}/regenerate_signing_secret">client.beta.organization.webhooks.<a href="./src/anthropic/resources/beta/organization/webhooks.py">regenerate_signing_secret</a>(webhook_endpoint_id) -> <a href="./src/anthropic/types/beta/organization/beta_organization_webhook_endpoint_signing_secret.py">BetaOrganizationWebhookEndpointSigningSecret</a></code>

### Apps

#### ProjectTagKeys

Types:

```python
from anthropic.types.beta.organization.apps import (
    BetaProjectTagKey,
    BetaTagKeyArchivedErrorDetails,
    BetaTagKeyNotListErrorDetails,
    BetaTagValueArchivedErrorDetails,
    BetaTagValueNotOnListErrorDetails,
    BetaTooManyListedTagValuesErrorDetails,
    BetaTooManyUnlistedTagValuesErrorDetails,
    BetaUnknownTagKeyErrorDetails,
    BetaTagKeyArchivedError,
    BetaTagKeyNotListError,
    BetaTagValueArchivedError,
    BetaTagValueNotOnListError,
    BetaTooManyListedTagValuesError,
    BetaTooManyUnlistedTagValuesError,
    BetaUnknownTagKeyError,
)
```

Methods:

- <code title="get /v1/organizations/apps/project_tag_keys/{project_tag_key_id}">client.beta.organization.apps.project_tag_keys.<a href="./src/anthropic/resources/beta/organization/apps/project_tag_keys/project_tag_keys.py">retrieve</a>(project_tag_key_id) -> <a href="./src/anthropic/types/beta/organization/apps/beta_project_tag_key.py">BetaProjectTagKey</a></code>
- <code title="get /v1/organizations/apps/project_tag_keys">client.beta.organization.apps.project_tag_keys.<a href="./src/anthropic/resources/beta/organization/apps/project_tag_keys/project_tag_keys.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/apps/project_tag_key_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/apps/beta_project_tag_key.py">SyncPageCursor[BetaProjectTagKey]</a></code>

##### Values

Types:

```python
from anthropic.types.beta.organization.apps.project_tag_keys import BetaProjectTagValue
```

Methods:

- <code title="post /v1/organizations/apps/project_tag_keys/{project_tag_key_id}/values">client.beta.organization.apps.project_tag_keys.values.<a href="./src/anthropic/resources/beta/organization/apps/project_tag_keys/values.py">create</a>(project_tag_key_id, \*\*<a href="src/anthropic/types/beta/organization/apps/project_tag_keys/value_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/apps/project_tag_keys/beta_project_tag_value.py">BetaProjectTagValue</a></code>
- <code title="get /v1/organizations/apps/project_tag_keys/{project_tag_key_id}/values">client.beta.organization.apps.project_tag_keys.values.<a href="./src/anthropic/resources/beta/organization/apps/project_tag_keys/values.py">list</a>(project_tag_key_id, \*\*<a href="src/anthropic/types/beta/organization/apps/project_tag_keys/value_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/apps/project_tag_keys/beta_project_tag_value.py">SyncPageCursor[BetaProjectTagValue]</a></code>

#### Projects

##### Tags

Types:

```python
from anthropic.types.beta.organization.apps.projects import BetaProjectTags
```

Methods:

- <code title="get /v1/organizations/apps/projects/{claude_project_id}/tags">client.beta.organization.apps.projects.tags.<a href="./src/anthropic/resources/beta/organization/apps/projects/tags.py">retrieve</a>(claude_project_id) -> <a href="./src/anthropic/types/beta/organization/apps/projects/beta_project_tags.py">BetaProjectTags</a></code>
- <code title="post /v1/organizations/apps/projects/{claude_project_id}/tags">client.beta.organization.apps.projects.tags.<a href="./src/anthropic/resources/beta/organization/apps/projects/tags.py">update</a>(claude_project_id, \*\*<a href="src/anthropic/types/beta/organization/apps/projects/tag_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/apps/projects/beta_project_tags.py">BetaProjectTags</a></code>

### ClaudeCode

#### ManagedSettings

Types:

```python
from anthropic.types.beta.organization.claude_code import (
    BetaCMEKFeatureUnsupportedErrorDetails,
    BetaRBACGroupManagedSettingsNotFoundErrorDetails,
    BetaRBACGroupOrderLimitExceededErrorDetails,
    BetaSettingsDocumentLimitExceededErrorDetails,
    BetaSettingsHistoryLimitExceededErrorDetails,
    BetaCMEKFeatureUnsupportedError,
    BetaRBACGroupOrderLimitExceededError,
    BetaSettingsDocumentLimitExceededError,
    BetaSettingsHistoryLimitExceededError,
    BetaRBACGroupManagedSettingsNotFoundError,
)
```

##### Configuration

Types:

```python
from anthropic.types.beta.organization.claude_code.managed_settings import (
    BetaClaudeCodeManagedSettingsConfiguration,
    BetaClaudeCodeManagedSettingsMode,
    BetaClaudeCodeManagedSettingsModeParam,
    BetaClaudeCodeManagedSettingsOrganizationMode,
    BetaClaudeCodeManagedSettingsOrganizationModeParam,
    BetaClaudeCodeManagedSettingsRBACGroupsMode,
    BetaClaudeCodeManagedSettingsRBACGroupsModeParam,
)
```

Methods:

- <code title="get /v1/organizations/claude_code/managed_settings/configuration">client.beta.organization.claude_code.managed_settings.configuration.<a href="./src/anthropic/resources/beta/organization/claude_code/managed_settings/configuration.py">retrieve</a>() -> <a href="./src/anthropic/types/beta/organization/claude_code/managed_settings/beta_claude_code_managed_settings_configuration.py">BetaClaudeCodeManagedSettingsConfiguration</a></code>
- <code title="post /v1/organizations/claude_code/managed_settings/configuration">client.beta.organization.claude_code.managed_settings.configuration.<a href="./src/anthropic/resources/beta/organization/claude_code/managed_settings/configuration.py">update</a>(\*\*<a href="src/anthropic/types/beta/organization/claude_code/managed_settings/configuration_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_code/managed_settings/beta_claude_code_managed_settings_configuration.py">BetaClaudeCodeManagedSettingsConfiguration</a></code>

##### RBACGroups

Types:

```python
from anthropic.types.beta.organization.claude_code.managed_settings import (
    BetaClaudeCodeRBACGroupManagedSettings,
    BetaClaudeCodeRBACGroupManagedSettingsSummary,
    BetaClaudeCodeRBACGroupStatus,
    BetaClaudeCodeRBACGroupStatusActive,
    BetaClaudeCodeRBACGroupStatusDeleted,
    BetaClaudeCodeRBACGroupStatusUnknown,
    BetaDeletedClaudeCodeRBACGroupManagedSettings,
)
```

Methods:

- <code title="get /v1/organizations/claude_code/managed_settings/rbac_groups/{rbac_group_id}">client.beta.organization.claude_code.managed_settings.rbac_groups.<a href="./src/anthropic/resources/beta/organization/claude_code/managed_settings/rbac_groups.py">retrieve</a>(rbac_group_id) -> <a href="./src/anthropic/types/beta/organization/claude_code/managed_settings/beta_claude_code_rbac_group_managed_settings.py">BetaClaudeCodeRBACGroupManagedSettings</a></code>
- <code title="get /v1/organizations/claude_code/managed_settings/rbac_groups">client.beta.organization.claude_code.managed_settings.rbac_groups.<a href="./src/anthropic/resources/beta/organization/claude_code/managed_settings/rbac_groups.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/claude_code/managed_settings/rbac_group_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_code/managed_settings/beta_claude_code_rbac_group_managed_settings_summary.py">SyncPageCursor[BetaClaudeCodeRBACGroupManagedSettingsSummary]</a></code>
- <code title="delete /v1/organizations/claude_code/managed_settings/rbac_groups/{rbac_group_id}">client.beta.organization.claude_code.managed_settings.rbac_groups.<a href="./src/anthropic/resources/beta/organization/claude_code/managed_settings/rbac_groups.py">delete</a>(rbac_group_id) -> <a href="./src/anthropic/types/beta/organization/claude_code/managed_settings/beta_deleted_claude_code_rbac_group_managed_settings.py">BetaDeletedClaudeCodeRBACGroupManagedSettings</a></code>
- <code title="post /v1/organizations/claude_code/managed_settings/rbac_groups/{rbac_group_id}">client.beta.organization.claude_code.managed_settings.rbac_groups.<a href="./src/anthropic/resources/beta/organization/claude_code/managed_settings/rbac_groups.py">set</a>(rbac_group_id, \*\*<a href="src/anthropic/types/beta/organization/claude_code/managed_settings/rbac_group_set_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_code/managed_settings/beta_claude_code_rbac_group_managed_settings.py">BetaClaudeCodeRBACGroupManagedSettings</a></code>

##### RBACGroupDefault

Types:

```python
from anthropic.types.beta.organization.claude_code.managed_settings import (
    BetaClaudeCodeRBACGroupDefaultManagedSettings,
)
```

Methods:

- <code title="get /v1/organizations/claude_code/managed_settings/rbac_group_default">client.beta.organization.claude_code.managed_settings.rbac_group_default.<a href="./src/anthropic/resources/beta/organization/claude_code/managed_settings/rbac_group_default.py">retrieve</a>() -> <a href="./src/anthropic/types/beta/organization/claude_code/managed_settings/beta_claude_code_rbac_group_default_managed_settings.py">BetaClaudeCodeRBACGroupDefaultManagedSettings</a></code>
- <code title="post /v1/organizations/claude_code/managed_settings/rbac_group_default">client.beta.organization.claude_code.managed_settings.rbac_group_default.<a href="./src/anthropic/resources/beta/organization/claude_code/managed_settings/rbac_group_default.py">update</a>(\*\*<a href="src/anthropic/types/beta/organization/claude_code/managed_settings/rbac_group_default_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_code/managed_settings/beta_claude_code_rbac_group_default_managed_settings.py">BetaClaudeCodeRBACGroupDefaultManagedSettings</a></code>

### ClaudeTag

Types:

```python
from anthropic.types.beta.organization import (
    BetaAPIKeyScopeMissingErrorDetails,
    BetaBundleAttachmentNotSupportedErrorDetails,
    BetaBundleLimitExceededErrorDetails,
    BetaBundleOnCallErrorDetails,
    BetaClaudeTagCredentialsNotEnabledErrorDetails,
    BetaClaudeTagDefaultSettingSource,
    BetaClaudeTagGuestPolicy,
    BetaClaudeTagGuestPolicyParam,
    BetaClaudeTagGuestPolicyAllow,
    BetaClaudeTagGuestPolicyAllowParam,
    BetaClaudeTagGuestPolicyChannelOnly,
    BetaClaudeTagGuestPolicyChannelOnlyParam,
    BetaClaudeTagGuestPolicyRestrict,
    BetaClaudeTagGuestPolicyRestrictParam,
    BetaClaudeTagReplyMode,
    BetaClaudeTagReplyModeParam,
    BetaClaudeTagReplyModeAlwaysAwake,
    BetaClaudeTagReplyModeAlwaysAwakeParam,
    BetaClaudeTagReplyModeAutomatic,
    BetaClaudeTagReplyModeAutomaticParam,
    BetaClaudeTagReplyModeMentionOnly,
    BetaClaudeTagReplyModeMentionOnlyParam,
    BetaClaudeTagReplyModeThread,
    BetaClaudeTagReplyModeThreadParam,
    BetaClaudeTagSettingSource,
    BetaClaudeTagSettingSources,
    BetaClaudeTagSettings,
    BetaClaudeTagSettingsCreateParam,
    BetaClaudeTagSettingsUpdateParam,
    BetaClaudeTagSlackChannelIdentifiers,
    BetaClaudeTagSlackChannelIdentifiersParam,
    BetaClaudeTagSlackChannelSettingSource,
    BetaClaudeTagSlackDefaultSettingSource,
    BetaClaudeTagSlackGridChannelSettingSource,
    BetaClaudeTagSlackParentChannelSettingSource,
    BetaClaudeTagSlackWorkspaceIdentifiers,
    BetaClaudeTagSlackWorkspaceSettingSource,
    BetaClaudeTagWritesNotEnabledErrorDetails,
    BetaComplianceConfigurationRestrictedErrorDetails,
    BetaDomainAlreadyExistsErrorDetails,
    BetaDomainLimitExceededErrorDetails,
    BetaDomainReadOnlyErrorDetails,
    BetaOrganizationLevelScopedAPIKeyRequiredErrorDetails,
    BetaPluginLimitExceededErrorDetails,
    BetaPluginNotAvailableErrorDetails,
    BetaRepositoryLimitExceededErrorDetails,
    BetaRepositoryNotAvailableErrorDetails,
    BetaRepositoryReadOnlyErrorDetails,
    BetaRepositoryRenamedErrorDetails,
    BetaRepositoryWritableErrorDetails,
    BetaSlackChannelSetUpEnvironmentNotFoundErrorDetails,
    BetaSlackChannelSetUpSettingsConflictErrorDetails,
    BetaSlackChannelSetUpSettingsRefusedErrorDetails,
    BetaBundleAttachmentNotSupportedError,
    BetaBundleLimitExceededError,
    BetaBundleOnCallError,
    BetaDomainLimitExceededError,
    BetaDomainReadOnlyError,
    BetaPluginLimitExceededError,
    BetaPluginNotAvailableError,
    BetaRepositoryLimitExceededError,
    BetaRepositoryNotAvailableError,
    BetaRepositoryReadOnlyError,
    BetaRepositoryRenamedError,
    BetaRepositoryWritableError,
    BetaSlackChannelSetUpSettingsRefusedError,
    BetaAPIKeyScopeMissingError,
    BetaClaudeTagCredentialsNotEnabledError,
    BetaClaudeTagWritesNotEnabledError,
    BetaComplianceConfigurationRestrictedError,
    BetaOrganizationLevelScopedAPIKeyRequiredError,
    BetaSlackChannelSetUpEnvironmentNotFoundError,
    BetaDomainAlreadyExistsError,
    BetaSlackChannelSetUpSettingsConflictError,
)
```

#### SlackChannels

Types:

```python
from anthropic.types.beta.organization.claude_tag import (
    BetaClaudeTagDeletedSlackChannel,
    BetaClaudeTagSlackChannel,
)
```

Methods:

- <code title="post /v1/organizations/claude_tag/slack_channels">client.beta.organization.claude_tag.slack_channels.<a href="./src/anthropic/resources/beta/organization/claude_tag/slack_channels.py">create</a>(\*\*<a href="src/anthropic/types/beta/organization/claude_tag/slack_channel_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_tag/beta_claude_tag_slack_channel.py">BetaClaudeTagSlackChannel</a></code>
- <code title="get /v1/organizations/claude_tag/slack_channels/{id}">client.beta.organization.claude_tag.slack_channels.<a href="./src/anthropic/resources/beta/organization/claude_tag/slack_channels.py">retrieve</a>(id, \*\*<a href="src/anthropic/types/beta/organization/claude_tag/slack_channel_retrieve_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_tag/beta_claude_tag_slack_channel.py">BetaClaudeTagSlackChannel</a></code>
- <code title="post /v1/organizations/claude_tag/slack_channels/{id}">client.beta.organization.claude_tag.slack_channels.<a href="./src/anthropic/resources/beta/organization/claude_tag/slack_channels.py">update</a>(id, \*\*<a href="src/anthropic/types/beta/organization/claude_tag/slack_channel_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_tag/beta_claude_tag_slack_channel.py">BetaClaudeTagSlackChannel</a></code>
- <code title="get /v1/organizations/claude_tag/slack_channels">client.beta.organization.claude_tag.slack_channels.<a href="./src/anthropic/resources/beta/organization/claude_tag/slack_channels.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/claude_tag/slack_channel_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_tag/beta_claude_tag_slack_channel.py">SyncPageCursor[BetaClaudeTagSlackChannel]</a></code>
- <code title="delete /v1/organizations/claude_tag/slack_channels/{id}">client.beta.organization.claude_tag.slack_channels.<a href="./src/anthropic/resources/beta/organization/claude_tag/slack_channels.py">delete</a>(id) -> <a href="./src/anthropic/types/beta/organization/claude_tag/beta_claude_tag_deleted_slack_channel.py">BetaClaudeTagDeletedSlackChannel</a></code>

#### SlackWorkspaces

Types:

```python
from anthropic.types.beta.organization.claude_tag import BetaClaudeTagSlackWorkspace
```

Methods:

- <code title="get /v1/organizations/claude_tag/slack_workspaces/{id}">client.beta.organization.claude_tag.slack_workspaces.<a href="./src/anthropic/resources/beta/organization/claude_tag/slack_workspaces.py">retrieve</a>(id, \*\*<a href="src/anthropic/types/beta/organization/claude_tag/slack_workspace_retrieve_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_tag/beta_claude_tag_slack_workspace.py">BetaClaudeTagSlackWorkspace</a></code>
- <code title="post /v1/organizations/claude_tag/slack_workspaces/{id}">client.beta.organization.claude_tag.slack_workspaces.<a href="./src/anthropic/resources/beta/organization/claude_tag/slack_workspaces.py">update</a>(id, \*\*<a href="src/anthropic/types/beta/organization/claude_tag/slack_workspace_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_tag/beta_claude_tag_slack_workspace.py">BetaClaudeTagSlackWorkspace</a></code>
- <code title="get /v1/organizations/claude_tag/slack_workspaces">client.beta.organization.claude_tag.slack_workspaces.<a href="./src/anthropic/resources/beta/organization/claude_tag/slack_workspaces.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/claude_tag/slack_workspace_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_tag/beta_claude_tag_slack_workspace.py">SyncPageCursor[BetaClaudeTagSlackWorkspace]</a></code>

#### Bundles

Types:

```python
from anthropic.types.beta.organization.claude_tag import BetaClaudeTagBundle
```

Methods:

- <code title="post /v1/organizations/claude_tag/bundles">client.beta.organization.claude_tag.bundles.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/bundles.py">create</a>(\*\*<a href="src/anthropic/types/beta/organization/claude_tag/bundle_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_tag/beta_claude_tag_bundle.py">BetaClaudeTagBundle</a></code>
- <code title="get /v1/organizations/claude_tag/bundles/{bundle_id}">client.beta.organization.claude_tag.bundles.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/bundles.py">retrieve</a>(bundle_id) -> <a href="./src/anthropic/types/beta/organization/claude_tag/beta_claude_tag_bundle.py">BetaClaudeTagBundle</a></code>
- <code title="post /v1/organizations/claude_tag/bundles/{bundle_id}">client.beta.organization.claude_tag.bundles.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/bundles.py">update</a>(bundle_id, \*\*<a href="src/anthropic/types/beta/organization/claude_tag/bundle_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_tag/beta_claude_tag_bundle.py">BetaClaudeTagBundle</a></code>
- <code title="get /v1/organizations/claude_tag/bundles">client.beta.organization.claude_tag.bundles.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/bundles.py">list</a>(\*\*<a href="src/anthropic/types/beta/organization/claude_tag/bundle_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_tag/beta_claude_tag_bundle.py">SyncPageCursor[BetaClaudeTagBundle]</a></code>

##### Plugins

Types:

```python
from anthropic.types.beta.organization.claude_tag.bundles import BetaClaudeTagBundlePlugins
```

Methods:

- <code title="get /v1/organizations/claude_tag/bundles/{bundle_id}/plugins">client.beta.organization.claude_tag.bundles.plugins.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/plugins.py">retrieve</a>(bundle_id) -> <a href="./src/anthropic/types/beta/organization/claude_tag/bundles/beta_claude_tag_bundle_plugins.py">BetaClaudeTagBundlePlugins</a></code>
- <code title="post /v1/organizations/claude_tag/bundles/{bundle_id}/plugins">client.beta.organization.claude_tag.bundles.plugins.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/plugins.py">update</a>(bundle_id, \*\*<a href="src/anthropic/types/beta/organization/claude_tag/bundles/plugin_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_tag/bundles/beta_claude_tag_bundle_plugins.py">BetaClaudeTagBundlePlugins</a></code>

##### Repositories

Types:

```python
from anthropic.types.beta.organization.claude_tag.bundles import BetaClaudeTagBundleRepositories
```

Methods:

- <code title="get /v1/organizations/claude_tag/bundles/{bundle_id}/repositories">client.beta.organization.claude_tag.bundles.repositories.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/repositories.py">retrieve</a>(bundle_id) -> <a href="./src/anthropic/types/beta/organization/claude_tag/bundles/beta_claude_tag_bundle_repositories.py">BetaClaudeTagBundleRepositories</a></code>
- <code title="post /v1/organizations/claude_tag/bundles/{bundle_id}/repositories">client.beta.organization.claude_tag.bundles.repositories.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/repositories.py">update</a>(bundle_id, \*\*<a href="src/anthropic/types/beta/organization/claude_tag/bundles/repository_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_tag/bundles/beta_claude_tag_bundle_repositories.py">BetaClaudeTagBundleRepositories</a></code>

##### Credentials

Types:

```python
from anthropic.types.beta.organization.claude_tag.bundles import (
    BetaClaudeTagBundleCredential,
    BetaClaudeTagBundleCredentialAnthropicOIDCAuth,
    BetaClaudeTagBundleCredentialAuth,
    BetaClaudeTagBundleCredentialAuthParam,
    BetaClaudeTagBundleCredentialAuthUpdateParam,
    BetaClaudeTagBundleCredentialAWSSigV4Auth,
    BetaClaudeTagBundleCredentialBasicAuth,
    BetaClaudeTagBundleCredentialBasicAuthParam,
    BetaClaudeTagBundleCredentialBearerAuth,
    BetaClaudeTagBundleCredentialBearerAuthParam,
    BetaClaudeTagBundleCredentialBodyParamAuth,
    BetaClaudeTagBundleCredentialGCPIAPAuth,
    BetaClaudeTagBundleCredentialGCPServiceAccountKeyAuth,
    BetaClaudeTagBundleCredentialGCPServiceAccountKeyAuthParam,
    BetaClaudeTagBundleCredentialGCPServiceAccountKeyAuthUpdateParam,
    BetaClaudeTagBundleCredentialHeader,
    BetaClaudeTagBundleCredentialHeaderParam,
    BetaClaudeTagBundleCredentialMCPOAuthAuth,
    BetaClaudeTagBundleCredentialOAuth2AuthorizationCodeAuth,
    BetaClaudeTagBundleCredentialOAuth2ClientCredentialsAuth,
    BetaClaudeTagBundleCredentialOAuth2JWTBearerAuth,
    BetaClaudeTagBundleCredentialOAuth2JWTBearerAuthParam,
    BetaClaudeTagBundleCredentialOAuth2JWTBearerAuthUpdateParam,
    BetaClaudeTagDeletedBundleCredential,
)
```

Methods:

- <code title="post /v1/organizations/claude_tag/bundles/{bundle_id}/credentials">client.beta.organization.claude_tag.bundles.credentials.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/credentials.py">create</a>(bundle_id, \*\*<a href="src/anthropic/types/beta/organization/claude_tag/bundles/credential_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_tag/bundles/beta_claude_tag_bundle_credential.py">BetaClaudeTagBundleCredential</a></code>
- <code title="get /v1/organizations/claude_tag/bundles/{bundle_id}/credentials/{credential_id}">client.beta.organization.claude_tag.bundles.credentials.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/credentials.py">retrieve</a>(credential_id, \*, bundle_id) -> <a href="./src/anthropic/types/beta/organization/claude_tag/bundles/beta_claude_tag_bundle_credential.py">BetaClaudeTagBundleCredential</a></code>
- <code title="post /v1/organizations/claude_tag/bundles/{bundle_id}/credentials/{credential_id}">client.beta.organization.claude_tag.bundles.credentials.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/credentials.py">update</a>(credential_id, \*, bundle_id, \*\*<a href="src/anthropic/types/beta/organization/claude_tag/bundles/credential_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_tag/bundles/beta_claude_tag_bundle_credential.py">BetaClaudeTagBundleCredential</a></code>
- <code title="get /v1/organizations/claude_tag/bundles/{bundle_id}/credentials">client.beta.organization.claude_tag.bundles.credentials.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/credentials.py">list</a>(bundle_id, \*\*<a href="src/anthropic/types/beta/organization/claude_tag/bundles/credential_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_tag/bundles/beta_claude_tag_bundle_credential.py">SyncPageCursor[BetaClaudeTagBundleCredential]</a></code>
- <code title="delete /v1/organizations/claude_tag/bundles/{bundle_id}/credentials/{credential_id}">client.beta.organization.claude_tag.bundles.credentials.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/credentials.py">delete</a>(credential_id, \*, bundle_id) -> <a href="./src/anthropic/types/beta/organization/claude_tag/bundles/beta_claude_tag_deleted_bundle_credential.py">BetaClaudeTagDeletedBundleCredential</a></code>

##### Domains

Types:

```python
from anthropic.types.beta.organization.claude_tag.bundles import (
    BetaClaudeTagBundleDomain,
    BetaClaudeTagBundleDomainAction,
    BetaClaudeTagBundleDomainActionParam,
    BetaClaudeTagBundleDomainAllow,
    BetaClaudeTagBundleDomainAllowParam,
    BetaClaudeTagBundleDomainBlock,
    BetaClaudeTagBundleDomainBlockParam,
    BetaClaudeTagBundleDomainMatch,
    BetaClaudeTagBundleDomainMatchParam,
    BetaClaudeTagBundleDomainMatchUpdateParam,
    BetaClaudeTagBundleDomainMethod,
    BetaClaudeTagDeletedBundleDomain,
)
```

Methods:

- <code title="post /v1/organizations/claude_tag/bundles/{bundle_id}/domains">client.beta.organization.claude_tag.bundles.domains.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/domains.py">create</a>(bundle_id, \*\*<a href="src/anthropic/types/beta/organization/claude_tag/bundles/domain_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_tag/bundles/beta_claude_tag_bundle_domain.py">BetaClaudeTagBundleDomain</a></code>
- <code title="get /v1/organizations/claude_tag/bundles/{bundle_id}/domains/{domain_id}">client.beta.organization.claude_tag.bundles.domains.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/domains.py">retrieve</a>(domain_id, \*, bundle_id) -> <a href="./src/anthropic/types/beta/organization/claude_tag/bundles/beta_claude_tag_bundle_domain.py">BetaClaudeTagBundleDomain</a></code>
- <code title="post /v1/organizations/claude_tag/bundles/{bundle_id}/domains/{domain_id}">client.beta.organization.claude_tag.bundles.domains.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/domains.py">update</a>(domain_id, \*, bundle_id, \*\*<a href="src/anthropic/types/beta/organization/claude_tag/bundles/domain_update_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_tag/bundles/beta_claude_tag_bundle_domain.py">BetaClaudeTagBundleDomain</a></code>
- <code title="get /v1/organizations/claude_tag/bundles/{bundle_id}/domains">client.beta.organization.claude_tag.bundles.domains.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/domains.py">list</a>(bundle_id, \*\*<a href="src/anthropic/types/beta/organization/claude_tag/bundles/domain_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_tag/bundles/beta_claude_tag_bundle_domain.py">SyncPageCursor[BetaClaudeTagBundleDomain]</a></code>
- <code title="delete /v1/organizations/claude_tag/bundles/{bundle_id}/domains/{domain_id}">client.beta.organization.claude_tag.bundles.domains.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/domains.py">delete</a>(domain_id, \*, bundle_id) -> <a href="./src/anthropic/types/beta/organization/claude_tag/bundles/beta_claude_tag_deleted_bundle_domain.py">BetaClaudeTagDeletedBundleDomain</a></code>

##### Targets

Types:

```python
from anthropic.types.beta.organization.claude_tag.bundles import (
    BetaClaudeTagBundleTarget,
    BetaClaudeTagBundleTargetCreateParam,
    BetaClaudeTagDeletedBundleTarget,
    BetaClaudeTagSlackChannelBundleTarget,
    BetaClaudeTagSlackChannelBundleTargetCreateParam,
    BetaClaudeTagSlackWorkspaceBundleTarget,
    BetaClaudeTagSlackWorkspaceBundleTargetCreateParam,
)
```

Methods:

- <code title="post /v1/organizations/claude_tag/bundles/{bundle_id}/targets">client.beta.organization.claude_tag.bundles.targets.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/targets.py">create</a>(bundle_id, \*\*<a href="src/anthropic/types/beta/organization/claude_tag/bundles/target_create_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_tag/bundles/beta_claude_tag_bundle_target.py">BetaClaudeTagBundleTarget</a></code>
- <code title="get /v1/organizations/claude_tag/bundles/{bundle_id}/targets/{target_id}">client.beta.organization.claude_tag.bundles.targets.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/targets.py">retrieve</a>(target_id, \*, bundle_id) -> <a href="./src/anthropic/types/beta/organization/claude_tag/bundles/beta_claude_tag_bundle_target.py">BetaClaudeTagBundleTarget</a></code>
- <code title="get /v1/organizations/claude_tag/bundles/{bundle_id}/targets">client.beta.organization.claude_tag.bundles.targets.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/targets.py">list</a>(bundle_id, \*\*<a href="src/anthropic/types/beta/organization/claude_tag/bundles/target_list_params.py">params</a>) -> <a href="./src/anthropic/types/beta/organization/claude_tag/bundles/beta_claude_tag_bundle_target.py">SyncPageCursor[BetaClaudeTagBundleTarget]</a></code>
- <code title="delete /v1/organizations/claude_tag/bundles/{bundle_id}/targets/{target_id}">client.beta.organization.claude_tag.bundles.targets.<a href="./src/anthropic/resources/beta/organization/claude_tag/bundles/targets.py">delete</a>(target_id, \*, bundle_id) -> <a href="./src/anthropic/types/beta/organization/claude_tag/bundles/beta_claude_tag_deleted_bundle_target.py">BetaClaudeTagDeletedBundleTarget</a></code>
