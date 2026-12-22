import typing as _t

from . import types
from ._types import (
    NOT_GIVEN,
    Omit,
    NoneType,
    NotGiven,
    OpenTelemetryTraces,
    OpenTelemetryOptions,
    OpenTelemetryClientOption,
    ResolvedOpenTelemetryTraces,
    ResolvedOpenTelemetryOptions,
    omit,
    not_given,
)
from ._utils import file_from_path
from ._client import Client, Stream, Timeout, Anthropic, AsyncClient, AsyncStream, AsyncAnthropic, RequestOptions
from ._models import BaseModel
from ._request import APIRequest
from ._version import __title__, __version__
from ._response import APIResponse as APIResponse, AsyncAPIResponse as AsyncAPIResponse
from ._constants import DEFAULT_TIMEOUT, DEFAULT_MAX_RETRIES, DEFAULT_CONNECTION_LIMITS
from ._exceptions import (
    APIError,
    ConflictError,
    NotFoundError,
    AnthropicError,
    APIStatusError,
    RateLimitError,
    RetryableError,
    APITimeoutError,
    BadRequestError,
    OverloadedError,
    CredentialsError,
    APIConnectionError,
    AuthenticationError,
    GatewayTimeoutError,
    InternalServerError,
    RequestTimeoutError,
    ContentTooLargeError,
    PaymentRequiredError,
    RequestTooLargeError,
    DeadlineExceededError,
    PermissionDeniedError,
    IdentityTokenFileError,
    HTTPNotImplementedError,
    PreconditionFailedError,
    ServiceUnavailableError,
    ClientClosedRequestError,
    UnprocessableEntityError,
    APIWebhookValidationError,
    APIResponseValidationError,
    RequestHeaderFieldsTooLargeError,
)
from ._middleware import (
    CallNext,
    Middleware,
    AsyncCallNext,
    MiddlewareInput,
    MiddlewareCallable,
    AsyncMiddlewareCallable,
)
from ._base_client import DefaultHttpxClient, DefaultAioHttpClient, DefaultAsyncHttpxClient
from ._utils._logs import setup_logging as _setup_logging
from .types.shared import (
    SkillNameTakenError,
    CMEKKeyDisabledError,
    CMEKNotApprovedError,
    StorageNotReadyError,
    RampLimitExceededError,
    CMEKKeyUnreachableError,
    OrganizationOnHoldError,
    UnsupportedCharsetError,
    InferenceGeoRequiredError,
    CMEKKeyNetworkBlockedError,
    LinkedBillingRequiredError,
    CMEKContextUnavailableError,
    ClaudeCodeVersionTooOldError,
    SandboxEgressRestrictedError,
    ContractSpendLimitReachedError,
    EnforcedSpendLimitReachedError,
    ParentOrganizationRequiredError,
    RequestBodyEncodingInvalidError,
    OrganizationTypeNotSupportedError,
    OrganizationURLFetchDisabledError,
    WorkspaceHumanReviewDisabledError,
    ClaudeCodeKeyCreatorNotMemberError,
    OrganizationMediaURLsDisabledError,
    RequestBodyEncodingUnsupportedError,
    RequestJSONValuesLimitExceededError,
    RequestBodyTooLargeAfterDecodingError,
    LinkedOrganizationSpendLimitReachedError,
    LinkedOrganizationBillingUnavailableError,
)
from .lib.middleware import (
    BetaFallbackState,
    BetaAutoResumeContext,
    BetaAutoResumeMiddleware,
    BetaRefusalFallbackMiddleware,
)
from .lib._parse._transform import transform_schema

__all__ = [
    "types",
    "__version__",
    "__title__",
    "NoneType",
    "NotGiven",
    "NOT_GIVEN",
    "not_given",
    "Omit",
    "omit",
    "AnthropicError",
    "APIError",
    "APIStatusError",
    "APITimeoutError",
    "APIConnectionError",
    "APIResponseValidationError",
    "RetryableError",
    "APIWebhookValidationError",
    "BadRequestError",
    "AuthenticationError",
    "PaymentRequiredError",
    "PermissionDeniedError",
    "NotFoundError",
    "RequestTimeoutError",
    "ConflictError",
    "PreconditionFailedError",
    "ContentTooLargeError",
    "RequestTooLargeError",
    "UnprocessableEntityError",
    "RateLimitError",
    "RequestHeaderFieldsTooLargeError",
    "ClientClosedRequestError",
    "InternalServerError",
    "HTTPNotImplementedError",
    "ServiceUnavailableError",
    "GatewayTimeoutError",
    "OverloadedError",
    "ClaudeCodeKeyCreatorNotMemberError",
    "ClaudeCodeVersionTooOldError",
    "CMEKKeyDisabledError",
    "CMEKKeyNetworkBlockedError",
    "CMEKNotApprovedError",
    "InferenceGeoRequiredError",
    "OrganizationOnHoldError",
    "OrganizationTypeNotSupportedError",
    "OrganizationURLFetchDisabledError",
    "ParentOrganizationRequiredError",
    "RequestBodyEncodingInvalidError",
    "RequestBodyEncodingUnsupportedError",
    "RequestJSONValuesLimitExceededError",
    "UnsupportedCharsetError",
    "WorkspaceHumanReviewDisabledError",
    "LinkedOrganizationBillingUnavailableError",
    "LinkedOrganizationSpendLimitReachedError",
    "LinkedBillingRequiredError",
    "OrganizationMediaURLsDisabledError",
    "SandboxEgressRestrictedError",
    "SkillNameTakenError",
    "RequestBodyTooLargeAfterDecodingError",
    "ContractSpendLimitReachedError",
    "EnforcedSpendLimitReachedError",
    "RampLimitExceededError",
    "CMEKContextUnavailableError",
    "CMEKKeyUnreachableError",
    "StorageNotReadyError",
    "DeadlineExceededError",
    "CredentialsError",
    "IdentityTokenFileError",
    "Timeout",
    "RequestOptions",
    "OpenTelemetryClientOption",
    "OpenTelemetryOptions",
    "OpenTelemetryTraces",
    "ResolvedOpenTelemetryOptions",
    "ResolvedOpenTelemetryTraces",
    "Client",
    "AsyncClient",
    "Stream",
    "AsyncStream",
    "Anthropic",
    "AsyncAnthropic",
    "APIRequest",
    "Middleware",
    "MiddlewareInput",
    "MiddlewareCallable",
    "AsyncMiddlewareCallable",
    "CallNext",
    "AsyncCallNext",
    "BetaAutoResumeMiddleware",
    "BetaAutoResumeContext",
    "BetaFallbackState",
    "BetaRefusalFallbackMiddleware",
    "file_from_path",
    "BaseModel",
    "DEFAULT_TIMEOUT",
    "DEFAULT_MAX_RETRIES",
    "DEFAULT_CONNECTION_LIMITS",
    "DefaultHttpxClient",
    "DefaultAsyncHttpxClient",
    "DefaultAioHttpClient",
    "beta_tool",
    "beta_async_tool",
    "transform_schema",
]

if not _t.TYPE_CHECKING:
    from ._utils._resources_proxy import resources as resources

# Loads these, so that `anthropic.lib.bedrock` works after `import anthropic`.
from .lib import (
    aws as _aws,
    vertex as _vertex,
    bedrock as _bedrock,
    foundry as _foundry,
    google_cloud as _google_cloud,
)

del _aws, _vertex, _bedrock, _foundry, _google_cloud

from .lib.tools import beta_tool, beta_async_tool
from .lib.streaming import *
from .lib.credentials import *
from ._cloud_clients.aws import AnthropicAWS as AnthropicAWS, AsyncAnthropicAWS as AsyncAnthropicAWS
from ._cloud_clients.vertex import *
from ._cloud_clients.bedrock import *
from ._cloud_clients.foundry import AnthropicFoundry as AnthropicFoundry, AsyncAnthropicFoundry as AsyncAnthropicFoundry
from ._cloud_clients.google_cloud import (
    AnthropicGoogleCloud as AnthropicGoogleCloud,
    AsyncAnthropicGoogleCloud as AsyncAnthropicGoogleCloud,
)

_setup_logging()

# Update the __module__ attribute for exported symbols so that
# error messages point to this module instead of the module
# it was originally defined in, e.g.
# anthropic._exceptions.NotFoundError -> anthropic.NotFoundError
__locals = locals()
for __name in __all__:
    if not __name.startswith("__"):
        try:
            __locals[__name].__module__ = "anthropic"
        except (TypeError, AttributeError):
            # Some of our exported symbols are builtins which we can't set attributes for.
            pass
