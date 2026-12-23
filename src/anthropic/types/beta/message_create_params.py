from __future__ import annotations

from typing import List, Union, Generic, Iterable, Optional
from typing_extensions import Literal, Required, TypeAlias, TypedDict

from ..._types import SequenceNotStr
from ..model_param import ModelParam
from .beta_message_param import BetaMessageParam
from .beta_metadata_param import BetaMetadataParam
from .parsed_beta_message import ResponseFormatT
from .beta_fallbacks_param import BetaFallbacksParam
from ..anthropic_beta_param import AnthropicBetaParam
from .beta_container_params import BetaContainerParams
from .beta_resumption_param import BetaResumptionParam
from .beta_text_block_param import BetaTextBlockParam
from .beta_tool_union_param import BetaToolUnionParam
from .beta_diagnostics_param import BetaDiagnosticsParam
from .beta_tool_choice_param import BetaToolChoiceParam
from .beta_output_config_param import BetaOutputConfigParam
from .beta_billing_policy_param import BetaBillingPolicyParam
from .beta_message_thread_param import BetaMessageThreadParam
from .beta_thinking_config_param import BetaThinkingConfigParam
from .beta_compaction_config_param import BetaCompactionConfigParam
from .beta_fallback_credit_token_param import BetaFallbackCreditTokenParam
from .beta_cache_control_ephemeral_param import BetaCacheControlEphemeralParam
from .beta_context_management_config_param import BetaContextManagementConfigParam
from .beta_request_mcp_server_url_definition_param import BetaRequestMCPServerURLDefinitionParam

__all__ = [
    "MessageCreateParamsBase",
    "Container",
    "FallbackCreditToken",
    "MessageCreateParamsNonStreaming",
    "MessageCreateParamsStreaming",
    "OutputFormat",
]


class MessageCreateParamsBase(TypedDict, total=False):
    max_tokens: Required[int]
    """The maximum number of tokens to generate before stopping.

    Note that our models may stop _before_ reaching this maximum. The limit applies
    to each call to the requested model. A request that uses server tools can call
    the model more than once, so `usage.output_tokens` can exceed `max_tokens`.

    Set to `0` to populate the
    [prompt cache](https://platform.claude.com/docs/en/build-with-claude/prompt-caching#pre-warming-the-cache)
    without generating a response.

    Different models have different maximum values for this parameter. See
    [models](https://platform.claude.com/docs/en/about-claude/models/overview) for
    details.
    """

    messages: Required[Iterable[BetaMessageParam]]
    """Input messages.

    Our models are trained to operate on alternating `user` and `assistant`
    conversational turns. When creating a new `Message`, you specify the prior
    conversational turns with the `messages` parameter, and the model then generates
    the next `Message` in the conversation. Consecutive `user` or `assistant` turns
    in your request will be combined into a single turn.

    Each input message must be an object with a `role` and `content`. You can
    specify a single `user`-role message, or you can include multiple `user` and
    `assistant` messages.

    If the final message uses the `assistant` role, the response content will
    continue immediately from the content in that message. This can be used to
    constrain part of the model's response. This is called prefill. On models that
    don't support prefill, creating a message that ends with a partial `assistant`
    response returns a 400 error. See
    [Prefill not supported](https://platform.claude.com/docs/en/api/errors#prefill-not-supported).

    Example with a single `user` message:

    ```json
    [{ "role": "user", "content": "Hello, Claude" }]
    ```

    Example with multiple conversational turns:

    ```json
    [
      { "role": "user", "content": "Hello there." },
      { "role": "assistant", "content": "Hi, I'm Claude. How can I help you?" },
      { "role": "user", "content": "Can you explain LLMs in plain English?" }
    ]
    ```

    Example with a partially-filled response from Claude, for models that support
    prefill:

    ```json
    [
      {
        "role": "user",
        "content": "What's the Greek name for Sun? (A) Sol (B) Helios (C) Sun"
      },
      { "role": "assistant", "content": "The best answer is (" }
    ]
    ```

    Each input message `content` may be either a single `string` or an array of
    content blocks, where each block has a specific `type`. Using a `string` for
    `content` is shorthand for an array of one content block of type `"text"`. The
    following input messages are equivalent:

    ```json
    { "role": "user", "content": "Hello, Claude" }
    ```

    ```json
    { "role": "user", "content": [{ "type": "text", "text": "Hello, Claude" }] }
    ```

    See
    [input examples](https://platform.claude.com/docs/en/build-with-claude/working-with-messages).

    Note that if you want to include a
    [system prompt](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices#give-claude-a-role),
    you can use the top-level `system` parameter.

    There is a limit of 100,000 messages in a single request.
    """

    model: Required[ModelParam]
    """The model that will complete your prompt.

    See [models](https://docs.anthropic.com/en/docs/models-overview) for additional
    details and options.
    """

    billing_policy: Optional[BetaBillingPolicyParam]
    """Declares which organization is billed for this request.

    `{"type": "billing_policy", "bill_to": "user_profile"}` bills the customer
    behind the user profile named in the `anthropic-user-profile-id` header, instead
    of your organization. If that customer has not linked an Anthropic organization
    to the profile, or has not allowed your organization to bill it, the request is
    rejected rather than billed to you. Omit the field, or send `"bill_to": "self"`
    (the default), to be billed as usual.

    Message Batches does not currently support billing the customer behind a user
    profile. In a batch, omit the field or send `"bill_to": "self"`. A request in a
    batch that sets `"bill_to": "user_profile"` gets an `errored` result with an
    `invalid_request_error`, nobody is billed for it, and the batch's other requests
    run as usual.
    """

    cache_control: Optional[BetaCacheControlEphemeralParam]
    """
    Top-level cache control automatically applies a cache_control marker to the last
    cacheable block in the request.
    """

    compaction: Optional[BetaCompactionConfigParam]
    """Compaction configuration.

    When set on `POST /v1/messages`, the request is a compaction request: the
    conversation in `messages` is summarized and the response holds only the
    resulting `compaction` block (`stop_reason` `"compaction"`), which later
    requests send first in `messages` in place of the messages it summarizes.
    `POST /v1/messages/count_tokens` accepts this parameter and ignores it: the
    count it returns is for the conversation in `messages` as sent. Cannot be
    combined with `context_management`.
    """

    container: Optional[Container]
    """Container identifier for reuse across requests."""

    context_management: Optional[BetaContextManagementConfigParam]
    """Context management configuration.

    This allows you to control how Claude manages context across multiple requests,
    such as whether to clear function results or not.
    """

    diagnostics: Optional[BetaDiagnosticsParam]
    """Request-level diagnostics.

    Supply `previous_message_id` to have the response include
    `diagnostics.cache_miss_reason` explaining any prompt-cache divergence from that
    prior request.
    """

    fallback_credit_token: Optional[FallbackCreditToken]
    """The `fallback_credit_token` from a prior refusal's `stop_details`.

    When a preceding request was refused and returned a `fallback_credit_token`,
    pass that code here on the retry to have the retry's cache-creation tokens for
    the prefix that was warm on the refused model billed at the cache-read rate.
    Must be redeemed by the same organization and workspace, with the same request
    body (optionally extended by one appended `assistant` message whose content is
    the partial text — with any trailing whitespace stripped from the final text
    block — and paired server-tool blocks streamed before the refusal; the
    appended-assistant form is not available for requests with `output_format` set
    or forced `tool_choice`), on an eligible fallback model, on the same platform,
    and within 5 minutes of the refusal; a mismatch is a 400. A token minted
    mid-server-tool-loop whose partial content was continuable may only be redeemed
    with the appended-assistant form — if an exact-body retry is rejected with a 400
    saying the token must be redeemed by continuing the partial response, retry with
    the appended-assistant form instead.

    When the appended-assistant form is used on a model that otherwise disallows
    assistant-turn prefill, this token also authorizes that one prefill.
    """

    fallbacks: Optional[BetaFallbacksParam]
    """
    Opt-in server-side retry on one or more substitute models when the requested
    model declines for policy reasons. Tried in order: if the first entry also
    declines, the second is tried, and so on. Some models don't support fallbacks;
    on those models, a list of fallback models returns a 400 error. See
    [Server-side fallback](https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback#server-side-fallback).
    The string "default" requests the requested model's server-defined default
    fallback configuration. On a model that doesn't support fallbacks, the request
    runs on the requested model alone, so a declined request stays declined.
    """

    inference_geo: Optional[str]
    """Specifies the geographic region for inference processing.

    If not specified, the workspace's `default_inference_geo` is used.
    """

    mcp_servers: Iterable[BetaRequestMCPServerURLDefinitionParam]
    """MCP servers to be utilized in this request"""

    metadata: BetaMetadataParam
    """An object describing metadata about the request."""

    output_config: BetaOutputConfigParam
    """Configuration options for the model's output, such as the output format."""

    resumption: Optional[BetaResumptionParam]
    """
    With `{"type": "enabled"}`, a response that stops at `max_tokens`, the server
    timeout, `pause_turn` or a refusal leaves any incomplete block out of `content`,
    and `stop_details.resumption` says whether a token continues the turn. After a
    refusal, the token is for another model. `{"type": "disabled"}`, the default,
    returns no token.
    """

    server_timeout_minutes: Optional[int]
    """How many minutes the server works on the request: an integer from 15 to 60.

    The default is 60. The value is an upper bound and is not precise. A request
    that is still running at the timeout ends in a `timeout_error`. With
    `resumption` enabled, it ends with `stop_reason: "server_timeout"` instead,
    unless it has no new output or the server cannot stop it cleanly. A client that
    enables `resumption` can set its own timeout to the same value.
    """

    service_tier: Literal["auto", "standard_only"]
    """
    Determines whether to use priority capacity (if available) or standard capacity
    for this request.

    Anthropic offers different levels of service for your API requests. See
    [service-tiers](https://platform.claude.com/docs/en/api/service-tiers) for
    details.
    """

    speed: Optional[Literal["standard", "fast"]]
    """The inference speed mode for this request.

    `"fast"` enables high output-tokens-per-second inference.

    Some models require the `fast-mode-2026-02-01` beta header when `speed` is
    `"fast"`. See
    [fast mode](https://platform.claude.com/docs/en/build-with-claude/fast-mode) for
    which models.
    """

    stop_sequences: SequenceNotStr[str]
    """Custom text sequences that will cause the model to stop generating.

    Our models will normally stop when they have naturally completed their turn,
    which will result in a response `stop_reason` of `"end_turn"`.

    If you want the model to stop generating when it encounters custom strings of
    text, you can use the `stop_sequences` parameter. If the model encounters one of
    the custom sequences, the response `stop_reason` value will be `"stop_sequence"`
    and the response `stop_sequence` value will contain the matched stop sequence.
    """

    system: Union[str, Iterable[BetaTextBlockParam]]
    """System prompt.

    A system prompt is a way of providing context and instructions to Claude, such
    as specifying a particular goal or role. See our
    [guide to system prompts](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices#give-claude-a-role).
    """

    thinking: BetaThinkingConfigParam
    """Configuration for Claude's thinking.

    With `{"type": "adaptive"}`, Claude decides when and how much to think. With
    `{"type": "enabled"}` (manual extended thinking), you set a `budget_tokens` of
    at least 1,024. Thinking tokens count toward your `max_tokens` limit.

    Which `type` values are accepted, and what happens when you omit `thinking`,
    depend on the model. See
    [thinking](https://platform.claude.com/docs/en/build-with-claude/thinking#configuring-thinking)
    for each model's behavior.
    """

    thread: Optional[BetaMessageThreadParam]
    """Server-held conversation state (a Thread).

    `{"type": "create"}` asks the server to hold this conversation's state under the
    response's `id`; `{"type": "continue", "previous_message_id": ...}` resumes from
    a previous response so only the new turn's messages are sent. The response shape
    is unchanged.
    """

    tool_choice: BetaToolChoiceParam
    """How the model should use the provided tools.

    The model can use a specific tool, any available tool, decide by itself, or not
    use tools at all.
    """

    tools: Iterable[BetaToolUnionParam]
    """Definitions of tools that the model may use.

    If you include `tools` in your API request, the model may return `tool_use`
    content blocks that represent the model's use of those tools. You can then run
    those tools using the tool input generated by the model and then optionally
    return results back to the model using `tool_result` content blocks.

    There are two types of tools: **client tools** and **server tools**. The
    behavior described below applies to client tools. For
    [server tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/server-tools),
    see their individual documentation as each has its own behavior (e.g., the
    [web search tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/web-search-tool)).

    Each tool definition includes:

    - `name`: Name of the tool.
    - `description`: Optional, but strongly-recommended description of the tool.
    - `input_schema`: [JSON schema](https://json-schema.org/draft/2020-12) for the
      tool `input` shape that the model will produce in `tool_use` output content
      blocks.

    For example, if you defined `tools` as:

    ```json
    [
      {
        "name": "get_stock_price",
        "description": "Get the current stock price for a given ticker symbol.",
        "input_schema": {
          "type": "object",
          "properties": {
            "ticker": {
              "type": "string",
              "description": "The stock ticker symbol, e.g. AAPL for Apple Inc."
            }
          },
          "required": ["ticker"]
        }
      }
    ]
    ```

    And then asked the model "What's the S&P 500 at today?", the model might produce
    `tool_use` content blocks in the response like this:

    ```json
    [
      {
        "type": "tool_use",
        "id": "toolu_01D7FLrfh4GYq7yT1ULFeyMV",
        "name": "get_stock_price",
        "input": { "ticker": "^GSPC" }
      }
    ]
    ```

    You might then run your `get_stock_price` tool with `{"ticker": "^GSPC"}` as an
    input, and return the following back to the model in a subsequent `user`
    message:

    ```json
    [
      {
        "type": "tool_result",
        "tool_use_id": "toolu_01D7FLrfh4GYq7yT1ULFeyMV",
        "content": "259.75 USD"
      }
    ]
    ```

    Tools can be used for workflows that include running client-side tools and
    functions, or more generally whenever you want the model to produce a particular
    JSON structure of output.

    See our
    [guide](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview)
    for more details.
    """

    betas: List[AnthropicBetaParam]
    """Optional header to specify the beta version(s) you want to use."""

    user_profile_id: str
    """The user profile ID to attribute this request to.

    Use when acting on behalf of a party other than your organization.
    """

    workspace_id: str
    """Optional header to select the Workspace for this request.

    The value is a Workspace ID (for example, `wrkspc_011CZkZaBF1tNoB5wlCeusgy`).

    Only needed for credentials that can act on more than one Workspace. A
    credential that belongs to a specific Workspace may omit it; if sent, it must
    match that Workspace.
    """


Container: TypeAlias = Union[BetaContainerParams, str]
"""Container identifier for reuse across requests."""

FallbackCreditToken: TypeAlias = Union[str, BetaFallbackCreditTokenParam]
"""The `fallback_credit_token` from a prior refusal's `stop_details`.

When a preceding request was refused and returned a `fallback_credit_token`,
pass that code here on the retry to have the retry's cache-creation tokens
for the prefix that was warm on the refused model billed at the cache-read
rate. Must be redeemed by the same organization and workspace, with the same
request body (optionally extended by one appended `assistant` message whose
content is the partial text — with any trailing whitespace stripped from
the final text block — and paired server-tool blocks streamed before the
refusal; the appended-assistant form is not available for requests with
`output_format` set or forced `tool_choice`), on an eligible fallback
model, on the same platform,
and within 5 minutes of the refusal; a mismatch is a 400. A token minted
mid-server-tool-loop whose partial content was continuable may only be
redeemed with the appended-assistant form — if an exact-body retry is
rejected with a 400 saying the token must be redeemed by continuing the
partial response, retry with the appended-assistant form instead.

When the appended-assistant form is used on a model that otherwise disallows
assistant-turn prefill, this token also authorizes that one prefill.
"""


class MessageCreateParamsNonStreaming(MessageCreateParamsBase, total=False):
    stream: Literal[False]
    """Whether to incrementally stream the response using server-sent events.

    When `true`, SDKs return a raw event stream.

    In the TypeScript, Python and Ruby SDKs, the recommended way to stream is
    `messages.stream()`. It sets `stream` for you and accumulates the events into
    the final message. See
    [Streaming with SDKs](https://platform.claude.com/docs/en/build-with-claude/streaming#streaming-with-sdks)
    for an example in each language.
    """


class MessageCreateParamsStreaming(MessageCreateParamsBase):
    stream: Required[Literal[True]]
    """Whether to incrementally stream the response using server-sent events.

    When `true`, SDKs return a raw event stream.

    In the TypeScript, Python and Ruby SDKs, the recommended way to stream is
    `messages.stream()`. It sets `stream` for you and accumulates the events into
    the final message. See
    [Streaming with SDKs](https://platform.claude.com/docs/en/build-with-claude/streaming#streaming-with-sdks)
    for an example in each language.
    """


MessageCreateParams = Union[MessageCreateParamsNonStreaming, MessageCreateParamsStreaming]


class ParseMessageCreateParamsBase(MessageCreateParamsBase, Generic[ResponseFormatT]):
    output_format: type[ResponseFormatT]  # type: ignore[misc]


class OutputFormat(TypedDict, total=False):
    schema: Required[object]
    """The JSON schema of the format"""

    type: Required[Literal["json_schema"]]
