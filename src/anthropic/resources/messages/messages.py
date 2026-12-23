from __future__ import annotations

import warnings
from typing import Type, Union, Mapping, Iterable, Optional, cast
from functools import partial
from typing_extensions import Literal, overload

import httpx2
import pydantic

from ..._data import DEPRECATED_MODELS, MODELS_TO_WARN_WITH_THINKING_ENABLED
from .batches import (
    Batches,
    AsyncBatches,
    BatchesWithRawResponse,
    AsyncBatchesWithRawResponse,
    BatchesWithStreamingResponse,
    AsyncBatchesWithStreamingResponse,
)
from ..._types import Body, Omit, Query, Headers, NotGiven, SequenceNotStr, omit, not_given
from ..._utils import is_given, required_args, strip_not_given
from ..._compat import cached_property
from ..._models import TypeAdapter
from ..._resource import SyncAPIResource, AsyncAPIResource
from ..._response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from ..._constants import DEFAULT_TIMEOUT, MODEL_NONSTREAMING_TOKENS
from ..._streaming import Stream, AsyncStream
from ..._base_client import (
    merge_headers,
    make_request_options,
)
from ...lib._tracing import messages_create_request_attributes
from ...lib.streaming import MessageStreamManager, AsyncMessageStreamManager
from ...types.message import Message
from ...types.model_param import ModelParam
from ...types.message_param import MessageParam
from ...lib._parse._response import ResponseFormatT, parse_response
from ...types.metadata_param import MetadataParam
from ...types.parsed_message import ParsedMessage
from ...lib._parse._transform import transformed_json_schema
from ...lib._stainless_helpers import (
    HELPER_METHOD_STREAM as _HELPER_METHOD_STREAM,
    STAINLESS_HELPER_METHOD_HEADER as _STAINLESS_HELPER_METHOD_HEADER,
    STAINLESS_STREAM_HELPER_HEADER as _STAINLESS_STREAM_HELPER_HEADER,
    helper_header as _helper_header,
)
from ...types.text_block_param import TextBlockParam
from ...types.tool_union_param import ToolUnionParam
from ...types.diagnostics_param import DiagnosticsParam
from ...types.tool_choice_param import ToolChoiceParam
from ...types.output_config_param import OutputConfigParam
from ...types.message_tokens_count import MessageTokensCount
from ...types.thinking_config_param import ThinkingConfigParam
from ...types.json_output_format_param import JSONOutputFormatParam
from ...types.raw_message_stream_event import RawMessageStreamEvent
from ...types.cache_control_ephemeral_param import CacheControlEphemeralParam
from ...types.message_count_tokens_tool_param import MessageCountTokensToolParam
from ...types.message_create_params_container_param import MessageCreateParamsContainerParam

__all__ = ["Messages", "AsyncMessages"]


class Messages(SyncAPIResource):
    @cached_property
    def batches(self) -> Batches:
        return Batches(self._client)

    @cached_property
    def with_raw_response(self) -> MessagesWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return MessagesWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> MessagesWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return MessagesWithStreamingResponse(self)

    @overload
    def create(
        self,
        *,
        max_tokens: int,
        messages: Iterable[MessageParam],
        model: ModelParam,
        cache_control: Optional[CacheControlEphemeralParam] | Omit = omit,
        container: Optional[MessageCreateParamsContainerParam] | Omit = omit,
        diagnostics: Optional[DiagnosticsParam] | Omit = omit,
        inference_geo: Optional[str] | Omit = omit,
        metadata: MetadataParam | Omit = omit,
        output_config: OutputConfigParam | Omit = omit,
        service_tier: Literal["auto", "standard_only"] | Omit = omit,
        speed: Optional[Literal["standard", "fast"]] | Omit = omit,
        stop_sequences: SequenceNotStr[str] | Omit = omit,
        stream: Literal[False] | Omit = omit,
        system: Union[str, Iterable[TextBlockParam]] | Omit = omit,
        thinking: ThinkingConfigParam | Omit = omit,
        tool_choice: ToolChoiceParam | Omit = omit,
        tools: Iterable[ToolUnionParam] | Omit = omit,
        user_profile_id: str | Omit = omit,
        workspace_id: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> Message:
        """
        Send a structured list of input messages with text and/or image content, and the
        model will generate the next message in the conversation.

        The Messages API can be used for either single queries or stateless multi-turn
        conversations.

        Learn more about the Messages API in our
        [user guide](https://platform.claude.com/docs/en/get-started)

        Args:
          max_tokens: The maximum number of tokens to generate before stopping.

              Note that our models may stop _before_ reaching this maximum. The limit applies
              to each call to the requested model. A request that uses server tools can call
              the model more than once, so `usage.output_tokens` can exceed `max_tokens`.

              Set to `0` to populate the
              [prompt cache](https://platform.claude.com/docs/en/build-with-claude/prompt-caching#pre-warming-the-cache)
              without generating a response.

              Different models have different maximum values for this parameter. See
              [models](https://platform.claude.com/docs/en/about-claude/models/overview) for
              details.

          messages: Input messages.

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

          model: The model that will complete your prompt.

              See [models](https://docs.anthropic.com/en/docs/models-overview) for additional
              details and options.

          cache_control: Top-level cache control automatically applies a cache_control marker to the last
              cacheable block in the request.

          container: Container identifier for reuse across requests.

          diagnostics: Request-level diagnostics. Supply `previous_message_id` to have the response
              include `diagnostics.cache_miss_reason` explaining any prompt-cache divergence
              from that prior request.

          inference_geo: Specifies the geographic region for inference processing. If not specified, the
              workspace's `default_inference_geo` is used.

          metadata: An object describing metadata about the request.

          output_config: Configuration options for the model's output, such as the output format.

          service_tier: Determines whether to use priority capacity (if available) or standard capacity
              for this request.

              Anthropic offers different levels of service for your API requests. See
              [service-tiers](https://platform.claude.com/docs/en/api/service-tiers) for
              details.

          speed: The inference speed mode for this request. `"fast"` enables high
              output-tokens-per-second inference.

              Some models require the `fast-mode-2026-02-01` beta header when `speed` is
              `"fast"`. See
              [fast mode](https://platform.claude.com/docs/en/build-with-claude/fast-mode) for
              which models.

          stop_sequences: Custom text sequences that will cause the model to stop generating.

              Our models will normally stop when they have naturally completed their turn,
              which will result in a response `stop_reason` of `"end_turn"`.

              If you want the model to stop generating when it encounters custom strings of
              text, you can use the `stop_sequences` parameter. If the model encounters one of
              the custom sequences, the response `stop_reason` value will be `"stop_sequence"`
              and the response `stop_sequence` value will contain the matched stop sequence.

          stream: Whether to incrementally stream the response using server-sent events. When
              `true`, SDKs return a raw event stream.

              In the TypeScript, Python and Ruby SDKs, the recommended way to stream is
              `messages.stream()`. It sets `stream` for you and accumulates the events into
              the final message. See
              [Streaming with SDKs](https://platform.claude.com/docs/en/build-with-claude/streaming#streaming-with-sdks)
              for an example in each language.

          system: System prompt.

              A system prompt is a way of providing context and instructions to Claude, such
              as specifying a particular goal or role. See our
              [guide to system prompts](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices#give-claude-a-role).

          thinking: Configuration for Claude's thinking.

              With `{"type": "adaptive"}`, Claude decides when and how much to think. With
              `{"type": "enabled"}` (manual extended thinking), you set a `budget_tokens` of
              at least 1,024. Thinking tokens count toward your `max_tokens` limit.

              Which `type` values are accepted, and what happens when you omit `thinking`,
              depend on the model. See
              [thinking](https://platform.claude.com/docs/en/build-with-claude/thinking#configuring-thinking)
              for each model's behavior.

          tool_choice: How the model should use the provided tools. The model can use a specific tool,
              any available tool, decide by itself, or not use tools at all.

          tools: Definitions of tools that the model may use.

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

          user_profile_id: The user profile ID to attribute this request to. Use when acting on behalf of a
              party other than your organization.

          workspace_id: Optional header to select the Workspace for this request. The value is a
              Workspace ID (for example, `wrkspc_011CZkZaBF1tNoB5wlCeusgy`).

              Only needed for credentials that can act on more than one Workspace. A
              credential that belongs to a specific Workspace may omit it; if sent, it must
              match that Workspace.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          AvailableToolsLimitExceededError:

          ClaudeCodeKeyCreatorNotMemberError:

          ClaudeCodeVersionTooOldError:

          CMEKKeyDisabledError:

          CMEKKeyNetworkBlockedError:

          CMEKNotApprovedError:

          CompactionBlockAmbiguousError:

          CompactionBlockMisplacedError:

          CompactionContentMismatchError:

          CompactionIncompleteTurnError:

          CompactionNothingToSummarizeError:

          CompactionSignatureInvalidError:

          CompactionTooManyToolReferencesError:

          CompactionToolChangesMismatchError:

          ImageDimensionsTooLargeError:

          InferenceGeoRequiredError:

          MediaDownloadFailedError:

          MediaProcessingFailedError:

          OrganizationOnHoldError:

          OrganizationURLFetchDisabledError:

          RequestBodyEncodingInvalidError:

          RequestBodyEncodingUnsupportedError:

          RequestJSONValuesLimitExceededError:

          ThreadAlreadyContinuedError:

          ThreadContinueInFlightError:

          ThreadFingerprintMismatchError:

          ThreadUnsupportedRequestError:

          ToolNameConflictError:

          ToolReferenceUnresolvedError:

          UserProfileRequiredError:

          LinkedOrganizationBillingUnavailableError:

          LinkedOrganizationSpendLimitReachedError:

          LinkedBillingRequiredError:

          OrganizationMediaURLsDisabledError:

          UserProfileBillingNotAuthorizedError:

          UserProfileNotBillableError:

          ThreadNotFoundError:

          SkillReadBlockedUndecryptableError:

          RequestBodyTooLargeAfterDecodingError:

          ContractSpendLimitReachedError:

          EnforcedSpendLimitReachedError:

          RampLimitExceededError:

          SchemaCompilationRateLimitExceededError:

          CMEKKeyUnreachableError:

          StorageNotReadyError:

          CompactionUnavailableError:
        """
        ...

    @overload
    def create(
        self,
        *,
        max_tokens: int,
        messages: Iterable[MessageParam],
        model: ModelParam,
        stream: Literal[True],
        cache_control: Optional[CacheControlEphemeralParam] | Omit = omit,
        container: Optional[MessageCreateParamsContainerParam] | Omit = omit,
        diagnostics: Optional[DiagnosticsParam] | Omit = omit,
        inference_geo: Optional[str] | Omit = omit,
        metadata: MetadataParam | Omit = omit,
        output_config: OutputConfigParam | Omit = omit,
        service_tier: Literal["auto", "standard_only"] | Omit = omit,
        speed: Optional[Literal["standard", "fast"]] | Omit = omit,
        stop_sequences: SequenceNotStr[str] | Omit = omit,
        system: Union[str, Iterable[TextBlockParam]] | Omit = omit,
        thinking: ThinkingConfigParam | Omit = omit,
        tool_choice: ToolChoiceParam | Omit = omit,
        tools: Iterable[ToolUnionParam] | Omit = omit,
        user_profile_id: str | Omit = omit,
        workspace_id: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> Stream[RawMessageStreamEvent]:
        """
        Send a structured list of input messages with text and/or image content, and the
        model will generate the next message in the conversation.

        The Messages API can be used for either single queries or stateless multi-turn
        conversations.

        Learn more about the Messages API in our
        [user guide](https://platform.claude.com/docs/en/get-started)

        Args:
          max_tokens: The maximum number of tokens to generate before stopping.

              Note that our models may stop _before_ reaching this maximum. The limit applies
              to each call to the requested model. A request that uses server tools can call
              the model more than once, so `usage.output_tokens` can exceed `max_tokens`.

              Set to `0` to populate the
              [prompt cache](https://platform.claude.com/docs/en/build-with-claude/prompt-caching#pre-warming-the-cache)
              without generating a response.

              Different models have different maximum values for this parameter. See
              [models](https://platform.claude.com/docs/en/about-claude/models/overview) for
              details.

          messages: Input messages.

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

          model: The model that will complete your prompt.

              See [models](https://docs.anthropic.com/en/docs/models-overview) for additional
              details and options.

          stream: Whether to incrementally stream the response using server-sent events. When
              `true`, SDKs return a raw event stream.

              In the TypeScript, Python and Ruby SDKs, the recommended way to stream is
              `messages.stream()`. It sets `stream` for you and accumulates the events into
              the final message. See
              [Streaming with SDKs](https://platform.claude.com/docs/en/build-with-claude/streaming#streaming-with-sdks)
              for an example in each language.

          cache_control: Top-level cache control automatically applies a cache_control marker to the last
              cacheable block in the request.

          container: Container identifier for reuse across requests.

          diagnostics: Request-level diagnostics. Supply `previous_message_id` to have the response
              include `diagnostics.cache_miss_reason` explaining any prompt-cache divergence
              from that prior request.

          inference_geo: Specifies the geographic region for inference processing. If not specified, the
              workspace's `default_inference_geo` is used.

          metadata: An object describing metadata about the request.

          output_config: Configuration options for the model's output, such as the output format.

          service_tier: Determines whether to use priority capacity (if available) or standard capacity
              for this request.

              Anthropic offers different levels of service for your API requests. See
              [service-tiers](https://platform.claude.com/docs/en/api/service-tiers) for
              details.

          speed: The inference speed mode for this request. `"fast"` enables high
              output-tokens-per-second inference.

              Some models require the `fast-mode-2026-02-01` beta header when `speed` is
              `"fast"`. See
              [fast mode](https://platform.claude.com/docs/en/build-with-claude/fast-mode) for
              which models.

          stop_sequences: Custom text sequences that will cause the model to stop generating.

              Our models will normally stop when they have naturally completed their turn,
              which will result in a response `stop_reason` of `"end_turn"`.

              If you want the model to stop generating when it encounters custom strings of
              text, you can use the `stop_sequences` parameter. If the model encounters one of
              the custom sequences, the response `stop_reason` value will be `"stop_sequence"`
              and the response `stop_sequence` value will contain the matched stop sequence.

          system: System prompt.

              A system prompt is a way of providing context and instructions to Claude, such
              as specifying a particular goal or role. See our
              [guide to system prompts](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices#give-claude-a-role).

          thinking: Configuration for Claude's thinking.

              With `{"type": "adaptive"}`, Claude decides when and how much to think. With
              `{"type": "enabled"}` (manual extended thinking), you set a `budget_tokens` of
              at least 1,024. Thinking tokens count toward your `max_tokens` limit.

              Which `type` values are accepted, and what happens when you omit `thinking`,
              depend on the model. See
              [thinking](https://platform.claude.com/docs/en/build-with-claude/thinking#configuring-thinking)
              for each model's behavior.

          tool_choice: How the model should use the provided tools. The model can use a specific tool,
              any available tool, decide by itself, or not use tools at all.

          tools: Definitions of tools that the model may use.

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

          user_profile_id: The user profile ID to attribute this request to. Use when acting on behalf of a
              party other than your organization.

          workspace_id: Optional header to select the Workspace for this request. The value is a
              Workspace ID (for example, `wrkspc_011CZkZaBF1tNoB5wlCeusgy`).

              Only needed for credentials that can act on more than one Workspace. A
              credential that belongs to a specific Workspace may omit it; if sent, it must
              match that Workspace.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          AvailableToolsLimitExceededError:

          ClaudeCodeKeyCreatorNotMemberError:

          ClaudeCodeVersionTooOldError:

          CMEKKeyDisabledError:

          CMEKKeyNetworkBlockedError:

          CMEKNotApprovedError:

          CompactionBlockAmbiguousError:

          CompactionBlockMisplacedError:

          CompactionContentMismatchError:

          CompactionIncompleteTurnError:

          CompactionNothingToSummarizeError:

          CompactionSignatureInvalidError:

          CompactionTooManyToolReferencesError:

          CompactionToolChangesMismatchError:

          ImageDimensionsTooLargeError:

          InferenceGeoRequiredError:

          MediaDownloadFailedError:

          MediaProcessingFailedError:

          OrganizationOnHoldError:

          OrganizationURLFetchDisabledError:

          RequestBodyEncodingInvalidError:

          RequestBodyEncodingUnsupportedError:

          RequestJSONValuesLimitExceededError:

          ThreadAlreadyContinuedError:

          ThreadContinueInFlightError:

          ThreadFingerprintMismatchError:

          ThreadUnsupportedRequestError:

          ToolNameConflictError:

          ToolReferenceUnresolvedError:

          UserProfileRequiredError:

          LinkedOrganizationBillingUnavailableError:

          LinkedOrganizationSpendLimitReachedError:

          LinkedBillingRequiredError:

          OrganizationMediaURLsDisabledError:

          UserProfileBillingNotAuthorizedError:

          UserProfileNotBillableError:

          ThreadNotFoundError:

          SkillReadBlockedUndecryptableError:

          RequestBodyTooLargeAfterDecodingError:

          ContractSpendLimitReachedError:

          EnforcedSpendLimitReachedError:

          RampLimitExceededError:

          SchemaCompilationRateLimitExceededError:

          CMEKKeyUnreachableError:

          StorageNotReadyError:

          CompactionUnavailableError:
        """
        ...

    @overload
    def create(
        self,
        *,
        max_tokens: int,
        messages: Iterable[MessageParam],
        model: ModelParam,
        stream: bool,
        cache_control: Optional[CacheControlEphemeralParam] | Omit = omit,
        container: Optional[MessageCreateParamsContainerParam] | Omit = omit,
        diagnostics: Optional[DiagnosticsParam] | Omit = omit,
        inference_geo: Optional[str] | Omit = omit,
        metadata: MetadataParam | Omit = omit,
        output_config: OutputConfigParam | Omit = omit,
        service_tier: Literal["auto", "standard_only"] | Omit = omit,
        speed: Optional[Literal["standard", "fast"]] | Omit = omit,
        stop_sequences: SequenceNotStr[str] | Omit = omit,
        system: Union[str, Iterable[TextBlockParam]] | Omit = omit,
        thinking: ThinkingConfigParam | Omit = omit,
        tool_choice: ToolChoiceParam | Omit = omit,
        tools: Iterable[ToolUnionParam] | Omit = omit,
        user_profile_id: str | Omit = omit,
        workspace_id: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> Message | Stream[RawMessageStreamEvent]:
        """
        Send a structured list of input messages with text and/or image content, and the
        model will generate the next message in the conversation.

        The Messages API can be used for either single queries or stateless multi-turn
        conversations.

        Learn more about the Messages API in our
        [user guide](https://platform.claude.com/docs/en/get-started)

        Args:
          max_tokens: The maximum number of tokens to generate before stopping.

              Note that our models may stop _before_ reaching this maximum. The limit applies
              to each call to the requested model. A request that uses server tools can call
              the model more than once, so `usage.output_tokens` can exceed `max_tokens`.

              Set to `0` to populate the
              [prompt cache](https://platform.claude.com/docs/en/build-with-claude/prompt-caching#pre-warming-the-cache)
              without generating a response.

              Different models have different maximum values for this parameter. See
              [models](https://platform.claude.com/docs/en/about-claude/models/overview) for
              details.

          messages: Input messages.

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

          model: The model that will complete your prompt.

              See [models](https://docs.anthropic.com/en/docs/models-overview) for additional
              details and options.

          stream: Whether to incrementally stream the response using server-sent events. When
              `true`, SDKs return a raw event stream.

              In the TypeScript, Python and Ruby SDKs, the recommended way to stream is
              `messages.stream()`. It sets `stream` for you and accumulates the events into
              the final message. See
              [Streaming with SDKs](https://platform.claude.com/docs/en/build-with-claude/streaming#streaming-with-sdks)
              for an example in each language.

          cache_control: Top-level cache control automatically applies a cache_control marker to the last
              cacheable block in the request.

          container: Container identifier for reuse across requests.

          diagnostics: Request-level diagnostics. Supply `previous_message_id` to have the response
              include `diagnostics.cache_miss_reason` explaining any prompt-cache divergence
              from that prior request.

          inference_geo: Specifies the geographic region for inference processing. If not specified, the
              workspace's `default_inference_geo` is used.

          metadata: An object describing metadata about the request.

          output_config: Configuration options for the model's output, such as the output format.

          service_tier: Determines whether to use priority capacity (if available) or standard capacity
              for this request.

              Anthropic offers different levels of service for your API requests. See
              [service-tiers](https://platform.claude.com/docs/en/api/service-tiers) for
              details.

          speed: The inference speed mode for this request. `"fast"` enables high
              output-tokens-per-second inference.

              Some models require the `fast-mode-2026-02-01` beta header when `speed` is
              `"fast"`. See
              [fast mode](https://platform.claude.com/docs/en/build-with-claude/fast-mode) for
              which models.

          stop_sequences: Custom text sequences that will cause the model to stop generating.

              Our models will normally stop when they have naturally completed their turn,
              which will result in a response `stop_reason` of `"end_turn"`.

              If you want the model to stop generating when it encounters custom strings of
              text, you can use the `stop_sequences` parameter. If the model encounters one of
              the custom sequences, the response `stop_reason` value will be `"stop_sequence"`
              and the response `stop_sequence` value will contain the matched stop sequence.

          system: System prompt.

              A system prompt is a way of providing context and instructions to Claude, such
              as specifying a particular goal or role. See our
              [guide to system prompts](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices#give-claude-a-role).

          thinking: Configuration for Claude's thinking.

              With `{"type": "adaptive"}`, Claude decides when and how much to think. With
              `{"type": "enabled"}` (manual extended thinking), you set a `budget_tokens` of
              at least 1,024. Thinking tokens count toward your `max_tokens` limit.

              Which `type` values are accepted, and what happens when you omit `thinking`,
              depend on the model. See
              [thinking](https://platform.claude.com/docs/en/build-with-claude/thinking#configuring-thinking)
              for each model's behavior.

          tool_choice: How the model should use the provided tools. The model can use a specific tool,
              any available tool, decide by itself, or not use tools at all.

          tools: Definitions of tools that the model may use.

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

          user_profile_id: The user profile ID to attribute this request to. Use when acting on behalf of a
              party other than your organization.

          workspace_id: Optional header to select the Workspace for this request. The value is a
              Workspace ID (for example, `wrkspc_011CZkZaBF1tNoB5wlCeusgy`).

              Only needed for credentials that can act on more than one Workspace. A
              credential that belongs to a specific Workspace may omit it; if sent, it must
              match that Workspace.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          AvailableToolsLimitExceededError:

          ClaudeCodeKeyCreatorNotMemberError:

          ClaudeCodeVersionTooOldError:

          CMEKKeyDisabledError:

          CMEKKeyNetworkBlockedError:

          CMEKNotApprovedError:

          CompactionBlockAmbiguousError:

          CompactionBlockMisplacedError:

          CompactionContentMismatchError:

          CompactionIncompleteTurnError:

          CompactionNothingToSummarizeError:

          CompactionSignatureInvalidError:

          CompactionTooManyToolReferencesError:

          CompactionToolChangesMismatchError:

          ImageDimensionsTooLargeError:

          InferenceGeoRequiredError:

          MediaDownloadFailedError:

          MediaProcessingFailedError:

          OrganizationOnHoldError:

          OrganizationURLFetchDisabledError:

          RequestBodyEncodingInvalidError:

          RequestBodyEncodingUnsupportedError:

          RequestJSONValuesLimitExceededError:

          ThreadAlreadyContinuedError:

          ThreadContinueInFlightError:

          ThreadFingerprintMismatchError:

          ThreadUnsupportedRequestError:

          ToolNameConflictError:

          ToolReferenceUnresolvedError:

          UserProfileRequiredError:

          LinkedOrganizationBillingUnavailableError:

          LinkedOrganizationSpendLimitReachedError:

          LinkedBillingRequiredError:

          OrganizationMediaURLsDisabledError:

          UserProfileBillingNotAuthorizedError:

          UserProfileNotBillableError:

          ThreadNotFoundError:

          SkillReadBlockedUndecryptableError:

          RequestBodyTooLargeAfterDecodingError:

          ContractSpendLimitReachedError:

          EnforcedSpendLimitReachedError:

          RampLimitExceededError:

          SchemaCompilationRateLimitExceededError:

          CMEKKeyUnreachableError:

          StorageNotReadyError:

          CompactionUnavailableError:
        """
        ...

    @required_args(["max_tokens", "messages", "model"], ["max_tokens", "messages", "model", "stream"])
    def create(
        self,
        *,
        max_tokens: int,
        messages: Iterable[MessageParam],
        model: ModelParam,
        cache_control: Optional[CacheControlEphemeralParam] | Omit = omit,
        container: Optional[MessageCreateParamsContainerParam] | Omit = omit,
        diagnostics: Optional[DiagnosticsParam] | Omit = omit,
        inference_geo: Optional[str] | Omit = omit,
        metadata: MetadataParam | Omit = omit,
        output_config: OutputConfigParam | Omit = omit,
        service_tier: Literal["auto", "standard_only"] | Omit = omit,
        speed: Optional[Literal["standard", "fast"]] | Omit = omit,
        stop_sequences: SequenceNotStr[str] | Omit = omit,
        stream: Literal[False] | Literal[True] | Omit = omit,
        system: Union[str, Iterable[TextBlockParam]] | Omit = omit,
        thinking: ThinkingConfigParam | Omit = omit,
        tool_choice: ToolChoiceParam | Omit = omit,
        tools: Iterable[ToolUnionParam] | Omit = omit,
        user_profile_id: str | Omit = omit,
        workspace_id: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> Message | Stream[RawMessageStreamEvent]:
        if not stream and not is_given(timeout) and self._client.timeout == DEFAULT_TIMEOUT:
            timeout = self._client._calculate_nonstreaming_timeout(
                max_tokens, MODEL_NONSTREAMING_TOKENS.get(model, None)
            )

        if model in DEPRECATED_MODELS:
            warnings.warn(
                f"The model '{model}' is deprecated and will reach end-of-life on {DEPRECATED_MODELS[model]}.\nPlease migrate to a newer model. Visit https://docs.anthropic.com/en/docs/resources/model-deprecations for more information.",
                DeprecationWarning,
                stacklevel=3,
            )

        if model in MODELS_TO_WARN_WITH_THINKING_ENABLED and thinking and thinking["type"] == "enabled":
            warnings.warn(
                f"Using Claude with {model} and 'thinking.type=enabled' is deprecated. Use 'thinking.type=adaptive' instead which results in better model performance in our testing: https://platform.claude.com/docs/en/build-with-claude/adaptive-thinking",
                UserWarning,
                stacklevel=3,
            )

        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-user-profile-id": user_profile_id,
                    "anthropic-workspace-id": workspace_id,
                }
            ),
            **(extra_headers or {}),
        }
        return self._post(
            "/v1/messages",
            body={
                "max_tokens": max_tokens,
                "messages": messages,
                "model": model,
                "cache_control": cache_control,
                "container": container,
                "diagnostics": diagnostics,
                "inference_geo": inference_geo,
                "metadata": metadata,
                "output_config": output_config,
                "service_tier": service_tier,
                "speed": speed,
                "stop_sequences": stop_sequences,
                "stream": stream,
                "system": system,
                "thinking": thinking,
                "tool_choice": tool_choice,
                "tools": tools,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                span_name="anthropic.messages.create",
                span_route="/v1/messages",
                span_attributes=messages_create_request_attributes,
            ),
            cast_to=Message,
            stream=stream or False,
            stream_cls=Stream[RawMessageStreamEvent],
        )

    def count_tokens(
        self,
        *,
        messages: Iterable[MessageParam],
        model: ModelParam,
        cache_control: Optional[CacheControlEphemeralParam] | Omit = omit,
        output_config: OutputConfigParam | Omit = omit,
        output_format: Optional[type] | Omit = omit,
        speed: Optional[Literal["standard", "fast"]] | Omit = omit,
        system: Union[str, Iterable[TextBlockParam]] | Omit = omit,
        thinking: ThinkingConfigParam | Omit = omit,
        tool_choice: ToolChoiceParam | Omit = omit,
        tools: Iterable[MessageCountTokensToolParam] | Omit = omit,
        user_profile_id: str | Omit = omit,
        workspace_id: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> MessageTokensCount:
        """
        Count the number of tokens in a Message.

        The Token Count API can be used to count the number of tokens in a Message,
        including tools, images, and documents, without creating it.

        Learn more about token counting in our
        [user guide](https://platform.claude.com/docs/en/build-with-claude/token-counting)

        Args:
          messages: Input messages.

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

          model: The model that will complete your prompt.

              See [models](https://docs.anthropic.com/en/docs/models-overview) for additional
              details and options.

          cache_control: Top-level cache control automatically applies a cache_control marker to the last
              cacheable block in the request.

          output_config: Configuration options for the model's output, such as the output format.

          speed: The inference speed mode for this request. `"fast"` enables high
              output-tokens-per-second inference.

              Some models require the `fast-mode-2026-02-01` beta header when `speed` is
              `"fast"`. See
              [fast mode](https://platform.claude.com/docs/en/build-with-claude/fast-mode) for
              which models.

          system: System prompt.

              A system prompt is a way of providing context and instructions to Claude, such
              as specifying a particular goal or role. See our
              [guide to system prompts](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices#give-claude-a-role).

          thinking: Configuration for Claude's thinking.

              With `{"type": "adaptive"}`, Claude decides when and how much to think. With
              `{"type": "enabled"}` (manual extended thinking), you set a `budget_tokens` of
              at least 1,024. Thinking tokens count toward your `max_tokens` limit.

              Which `type` values are accepted, and what happens when you omit `thinking`,
              depend on the model. See
              [thinking](https://platform.claude.com/docs/en/build-with-claude/thinking#configuring-thinking)
              for each model's behavior.

          tool_choice: How the model should use the provided tools. The model can use a specific tool,
              any available tool, decide by itself, or not use tools at all.

          tools: Definitions of tools that the model may use.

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

          user_profile_id: The user profile ID to attribute this request to. Use when acting on behalf of a
              party other than your organization.

          workspace_id: Optional header to select the Workspace for this request. The value is a
              Workspace ID (for example, `wrkspc_011CZkZaBF1tNoB5wlCeusgy`).

              Only needed for credentials that can act on more than one Workspace. A
              credential that belongs to a specific Workspace may omit it; if sent, it must
              match that Workspace.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          AvailableToolsLimitExceededError:

          ClaudeCodeKeyCreatorNotMemberError:

          CompactionBlockAmbiguousError:

          CompactionBlockMisplacedError:

          CompactionContentMismatchError:

          CompactionNothingToSummarizeError:

          CompactionSignatureInvalidError:

          CompactionToolChangesMismatchError:

          DocumentTextLimitExceededError:

          MediaProcessingFailedError:

          OrganizationOnHoldError:

          OrganizationURLFetchDisabledError:

          RequestBodyEncodingInvalidError:

          RequestBodyEncodingUnsupportedError:

          RequestJSONValuesLimitExceededError:

          ToolNameConflictError:

          ToolReferenceUnresolvedError:

          OrganizationMediaURLsDisabledError:

          RequestBodyTooLargeAfterDecodingError:

          EnforcedSpendLimitReachedError:

          CompactionUnavailableError:
        """
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-user-profile-id": user_profile_id,
                    "anthropic-workspace-id": workspace_id,
                }
            ),
            **(extra_headers or {}),
        }

        # Transform output_format if provided
        transformed_output_format: Optional[JSONOutputFormatParam] | NotGiven = not_given

        if is_given(output_format) and output_format is not None:
            if isinstance(output_format, (str, Mapping)):
                raise TypeError(
                    "`output_format` must be a type; pass a schema dict as `output_config={'format': ...}` instead"
                )
            adapted_type: TypeAdapter[type] = TypeAdapter(output_format)

            try:
                schema = transformed_json_schema(adapted_type)
                transformed_output_format = JSONOutputFormatParam(schema=schema, type="json_schema")
            except pydantic.errors.PydanticSchemaGenerationError as e:
                raise TypeError(
                    (
                        "Could not generate JSON schema for the given `output_format` type. "
                        "Use a type that works with `pydantic.TypeAdapter`"
                    )
                ) from e

        # Merge output_format into output_config
        merged_output_config: OutputConfigParam | Omit = omit
        if is_given(transformed_output_format):
            if is_given(output_config):
                merged_output_config = {**output_config, "format": transformed_output_format}
            else:
                merged_output_config = {"format": transformed_output_format}
        elif is_given(output_config):
            merged_output_config = output_config

        return self._post(
            "/v1/messages/count_tokens",
            body={
                "messages": messages,
                "model": model,
                "cache_control": cache_control,
                "output_config": merged_output_config,
                "speed": speed,
                "system": system,
                "thinking": thinking,
                "tool_choice": tool_choice,
                "tools": tools,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                span_name="anthropic.messages.count_tokens",
                span_route="/v1/messages/count_tokens",
            ),
            cast_to=MessageTokensCount,
        )

    def parse(
        self,
        *,
        max_tokens: int,
        messages: Iterable[MessageParam],
        model: ModelParam,
        cache_control: Optional[CacheControlEphemeralParam] | Omit = omit,
        container: Optional[MessageCreateParamsContainerParam] | Omit = omit,
        diagnostics: Optional[DiagnosticsParam] | Omit = omit,
        inference_geo: Optional[str] | Omit = omit,
        metadata: MetadataParam | Omit = omit,
        output_config: OutputConfigParam | Omit = omit,
        service_tier: Literal["auto", "standard_only"] | Omit = omit,
        speed: Optional[Literal["standard", "fast"]] | Omit = omit,
        stop_sequences: SequenceNotStr[str] | Omit = omit,
        system: Union[str, Iterable[TextBlockParam]] | Omit = omit,
        thinking: ThinkingConfigParam | Omit = omit,
        tool_choice: ToolChoiceParam | Omit = omit,
        tools: Iterable[ToolUnionParam] | Omit = omit,
        user_profile_id: str | Omit = omit,
        workspace_id: str | Omit = omit,
        output_format: Optional[type[ResponseFormatT]] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> ParsedMessage[ResponseFormatT]:
        """
        Creates a message the same way `create` does, and parses the response text into
        the `output_format` type.

        Pass a type, such as a Pydantic model, as `output_format` to send its JSON
        schema as `output_config.format` and get the result as `parsed_output`.

        Args:
          max_tokens: The maximum number of tokens to generate before stopping.

              Note that our models may stop _before_ reaching this maximum. The limit applies
              to each call to the requested model. A request that uses server tools can call
              the model more than once, so `usage.output_tokens` can exceed `max_tokens`.

              Set to `0` to populate the
              [prompt cache](https://platform.claude.com/docs/en/build-with-claude/prompt-caching#pre-warming-the-cache)
              without generating a response.

              Different models have different maximum values for this parameter. See
              [models](https://platform.claude.com/docs/en/about-claude/models/overview) for
              details.

          messages: Input messages.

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

          model: The model that will complete your prompt.

              See [models](https://docs.anthropic.com/en/docs/models-overview) for additional
              details and options.

          cache_control: Top-level cache control automatically applies a cache_control marker to the last
              cacheable block in the request.

          container: Container identifier for reuse across requests.

          diagnostics: Request-level diagnostics. Supply `previous_message_id` to have the response
              include `diagnostics.cache_miss_reason` explaining any prompt-cache divergence
              from that prior request.

          inference_geo: Specifies the geographic region for inference processing. If not specified, the
              workspace's `default_inference_geo` is used.

          metadata: An object describing metadata about the request.

          output_config: Configuration options for the model's output, such as the output format.

          service_tier: Determines whether to use priority capacity (if available) or standard capacity
              for this request.

              Anthropic offers different levels of service for your API requests. See
              [service-tiers](https://platform.claude.com/docs/en/api/service-tiers) for
              details.

          speed: The inference speed mode for this request. `"fast"` enables high
              output-tokens-per-second inference.

              Some models require the `fast-mode-2026-02-01` beta header when `speed` is
              `"fast"`. See
              [fast mode](https://platform.claude.com/docs/en/build-with-claude/fast-mode) for
              which models.

          stop_sequences: Custom text sequences that will cause the model to stop generating.

              Our models will normally stop when they have naturally completed their turn,
              which will result in a response `stop_reason` of `"end_turn"`.

              If you want the model to stop generating when it encounters custom strings of
              text, you can use the `stop_sequences` parameter. If the model encounters one of
              the custom sequences, the response `stop_reason` value will be `"stop_sequence"`
              and the response `stop_sequence` value will contain the matched stop sequence.

          system: System prompt.

              A system prompt is a way of providing context and instructions to Claude, such
              as specifying a particular goal or role. See our
              [guide to system prompts](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices#give-claude-a-role).

          thinking: Configuration for Claude's thinking.

              With `{"type": "adaptive"}`, Claude decides when and how much to think. With
              `{"type": "enabled"}` (manual extended thinking), you set a `budget_tokens` of
              at least 1,024. Thinking tokens count toward your `max_tokens` limit.

              Which `type` values are accepted, and what happens when you omit `thinking`,
              depend on the model. See
              [thinking](https://platform.claude.com/docs/en/build-with-claude/thinking#configuring-thinking)
              for each model's behavior.

          tool_choice: How the model should use the provided tools. The model can use a specific tool,
              any available tool, decide by itself, or not use tools at all.

          tools: Definitions of tools that the model may use.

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

          user_profile_id: The user profile ID to attribute this request to. Use when acting on behalf of a
              party other than your organization.

          workspace_id: Optional header to select the Workspace for this request. The value is a
              Workspace ID (for example, `wrkspc_011CZkZaBF1tNoB5wlCeusgy`).

              Only needed for credentials that can act on more than one Workspace. A
              credential that belongs to a specific Workspace may omit it; if sent, it must
              match that Workspace.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          AvailableToolsLimitExceededError:

          ClaudeCodeKeyCreatorNotMemberError:

          ClaudeCodeVersionTooOldError:

          CMEKKeyDisabledError:

          CMEKKeyNetworkBlockedError:

          CMEKNotApprovedError:

          CompactionBlockAmbiguousError:

          CompactionBlockMisplacedError:

          CompactionContentMismatchError:

          CompactionIncompleteTurnError:

          CompactionNothingToSummarizeError:

          CompactionSignatureInvalidError:

          CompactionTooManyToolReferencesError:

          CompactionToolChangesMismatchError:

          ImageDimensionsTooLargeError:

          InferenceGeoRequiredError:

          MediaDownloadFailedError:

          MediaProcessingFailedError:

          OrganizationOnHoldError:

          OrganizationURLFetchDisabledError:

          RequestBodyEncodingInvalidError:

          RequestBodyEncodingUnsupportedError:

          RequestJSONValuesLimitExceededError:

          ThreadAlreadyContinuedError:

          ThreadContinueInFlightError:

          ThreadFingerprintMismatchError:

          ThreadUnsupportedRequestError:

          ToolNameConflictError:

          ToolReferenceUnresolvedError:

          UserProfileRequiredError:

          LinkedOrganizationBillingUnavailableError:

          LinkedOrganizationSpendLimitReachedError:

          LinkedBillingRequiredError:

          OrganizationMediaURLsDisabledError:

          UserProfileBillingNotAuthorizedError:

          UserProfileNotBillableError:

          ThreadNotFoundError:

          SkillReadBlockedUndecryptableError:

          RequestBodyTooLargeAfterDecodingError:

          ContractSpendLimitReachedError:

          EnforcedSpendLimitReachedError:

          RampLimitExceededError:

          SchemaCompilationRateLimitExceededError:

          CMEKKeyUnreachableError:

          StorageNotReadyError:

          CompactionUnavailableError:
        """
        params = {
            "max_tokens": max_tokens,
            "messages": messages,
            "model": model,
            "cache_control": cache_control,
            "container": container,
            "diagnostics": diagnostics,
            "inference_geo": inference_geo,
            "metadata": metadata,
            "output_config": output_config,
            "service_tier": service_tier,
            "speed": speed,
            "stop_sequences": stop_sequences,
            "system": system,
            "thinking": thinking,
            "tool_choice": tool_choice,
            "tools": tools,
        }

        headers = {
            "anthropic-user-profile-id": user_profile_id,
            "anthropic-workspace-id": workspace_id,
        }

        if not is_given(timeout) and self._client.timeout == DEFAULT_TIMEOUT:
            timeout = self._client._calculate_nonstreaming_timeout(
                max_tokens, MODEL_NONSTREAMING_TOKENS.get(model, None)
            )

        if model in DEPRECATED_MODELS:
            warnings.warn(
                f"The model '{model}' is deprecated and will reach end-of-life on {DEPRECATED_MODELS[model]}.\nPlease migrate to a newer model. Visit https://docs.anthropic.com/en/docs/resources/model-deprecations for more information.",
                DeprecationWarning,
                stacklevel=3,
            )

        if model in MODELS_TO_WARN_WITH_THINKING_ENABLED and thinking and thinking["type"] == "enabled":
            warnings.warn(
                f"Using Claude with {model} and 'thinking.type=enabled' is deprecated. Use 'thinking.type=adaptive' instead which results in better model performance in our testing: https://platform.claude.com/docs/en/build-with-claude/adaptive-thinking",
                UserWarning,
                stacklevel=3,
            )

        extra_headers = merge_headers(
            _helper_header("messages.parse"),
            strip_not_given(headers),
            extra_headers or {},
        )

        transformed_output_format: Optional[JSONOutputFormatParam] | NotGiven = not_given

        if is_given(output_format) and output_format is not None:
            if isinstance(output_format, (str, Mapping)):
                raise TypeError(
                    "`output_format` must be a type; pass a schema dict as `output_config={'format': ...}` instead"
                )
            adapted_type: TypeAdapter[ResponseFormatT] = TypeAdapter(output_format)

            try:
                schema = transformed_json_schema(adapted_type)
                transformed_output_format = JSONOutputFormatParam(schema=schema, type="json_schema")
            except pydantic.errors.PydanticSchemaGenerationError as e:
                raise TypeError(
                    (
                        "Could not generate JSON schema for the given `output_format` type. "
                        "Use a type that works with `pydantic.TypeAdapter`"
                    )
                ) from e

        def parser(response: Message) -> ParsedMessage[ResponseFormatT]:
            return parse_response(
                response=response,
                output_format=cast(
                    ResponseFormatT,
                    output_format if is_given(output_format) and output_format is not None else not_given,
                ),
            )

        # Merge output_format into output_config
        merged_output_config: OutputConfigParam | Omit = omit
        if is_given(transformed_output_format):
            if is_given(output_config):
                merged_output_config = {**output_config, "format": transformed_output_format}
            else:
                merged_output_config = {"format": transformed_output_format}
        elif is_given(output_config):
            merged_output_config = output_config

        options = make_request_options(
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            span_name="anthropic.messages.create",
            span_route="/v1/messages",
            span_attributes=messages_create_request_attributes,
            post_parser=parser,
        )
        return self._post(
            "/v1/messages",
            body={**params, "output_config": merged_output_config},
            options=options,
            cast_to=cast("Type[ParsedMessage[ResponseFormatT]]", Message),
            stream=False,
        )

    def stream(
        self,
        *,
        max_tokens: int,
        messages: Iterable[MessageParam],
        model: ModelParam,
        cache_control: Optional[CacheControlEphemeralParam] | Omit = omit,
        container: Optional[MessageCreateParamsContainerParam] | Omit = omit,
        diagnostics: Optional[DiagnosticsParam] | Omit = omit,
        inference_geo: Optional[str] | Omit = omit,
        metadata: MetadataParam | Omit = omit,
        output_config: OutputConfigParam | Omit = omit,
        service_tier: Literal["auto", "standard_only"] | Omit = omit,
        speed: Optional[Literal["standard", "fast"]] | Omit = omit,
        stop_sequences: SequenceNotStr[str] | Omit = omit,
        system: Union[str, Iterable[TextBlockParam]] | Omit = omit,
        thinking: ThinkingConfigParam | Omit = omit,
        tool_choice: ToolChoiceParam | Omit = omit,
        tools: Iterable[ToolUnionParam] | Omit = omit,
        user_profile_id: str | Omit = omit,
        workspace_id: str | Omit = omit,
        output_format: Optional[type[ResponseFormatT]] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> MessageStreamManager[ResponseFormatT]:
        """
        Streams a message through a MessageStream, which accumulates the streamed events
        and parses tool inputs and structured output.

        Pass a type, such as a Pydantic model, as `output_format` to send its JSON
        schema as `output_config.format` and get the result as `parsed_output`.

        Args:
          max_tokens: The maximum number of tokens to generate before stopping.

              Note that our models may stop _before_ reaching this maximum. The limit applies
              to each call to the requested model. A request that uses server tools can call
              the model more than once, so `usage.output_tokens` can exceed `max_tokens`.

              Set to `0` to populate the
              [prompt cache](https://platform.claude.com/docs/en/build-with-claude/prompt-caching#pre-warming-the-cache)
              without generating a response.

              Different models have different maximum values for this parameter. See
              [models](https://platform.claude.com/docs/en/about-claude/models/overview) for
              details.

          messages: Input messages.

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

          model: The model that will complete your prompt.

              See [models](https://docs.anthropic.com/en/docs/models-overview) for additional
              details and options.

          cache_control: Top-level cache control automatically applies a cache_control marker to the last
              cacheable block in the request.

          container: Container identifier for reuse across requests.

          diagnostics: Request-level diagnostics. Supply `previous_message_id` to have the response
              include `diagnostics.cache_miss_reason` explaining any prompt-cache divergence
              from that prior request.

          inference_geo: Specifies the geographic region for inference processing. If not specified, the
              workspace's `default_inference_geo` is used.

          metadata: An object describing metadata about the request.

          output_config: Configuration options for the model's output, such as the output format.

          service_tier: Determines whether to use priority capacity (if available) or standard capacity
              for this request.

              Anthropic offers different levels of service for your API requests. See
              [service-tiers](https://platform.claude.com/docs/en/api/service-tiers) for
              details.

          speed: The inference speed mode for this request. `"fast"` enables high
              output-tokens-per-second inference.

              Some models require the `fast-mode-2026-02-01` beta header when `speed` is
              `"fast"`. See
              [fast mode](https://platform.claude.com/docs/en/build-with-claude/fast-mode) for
              which models.

          stop_sequences: Custom text sequences that will cause the model to stop generating.

              Our models will normally stop when they have naturally completed their turn,
              which will result in a response `stop_reason` of `"end_turn"`.

              If you want the model to stop generating when it encounters custom strings of
              text, you can use the `stop_sequences` parameter. If the model encounters one of
              the custom sequences, the response `stop_reason` value will be `"stop_sequence"`
              and the response `stop_sequence` value will contain the matched stop sequence.

          system: System prompt.

              A system prompt is a way of providing context and instructions to Claude, such
              as specifying a particular goal or role. See our
              [guide to system prompts](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices#give-claude-a-role).

          thinking: Configuration for Claude's thinking.

              With `{"type": "adaptive"}`, Claude decides when and how much to think. With
              `{"type": "enabled"}` (manual extended thinking), you set a `budget_tokens` of
              at least 1,024. Thinking tokens count toward your `max_tokens` limit.

              Which `type` values are accepted, and what happens when you omit `thinking`,
              depend on the model. See
              [thinking](https://platform.claude.com/docs/en/build-with-claude/thinking#configuring-thinking)
              for each model's behavior.

          tool_choice: How the model should use the provided tools. The model can use a specific tool,
              any available tool, decide by itself, or not use tools at all.

          tools: Definitions of tools that the model may use.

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

          user_profile_id: The user profile ID to attribute this request to. Use when acting on behalf of a
              party other than your organization.

          workspace_id: Optional header to select the Workspace for this request. The value is a
              Workspace ID (for example, `wrkspc_011CZkZaBF1tNoB5wlCeusgy`).

              Only needed for credentials that can act on more than one Workspace. A
              credential that belongs to a specific Workspace may omit it; if sent, it must
              match that Workspace.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          AvailableToolsLimitExceededError:

          ClaudeCodeKeyCreatorNotMemberError:

          ClaudeCodeVersionTooOldError:

          CMEKKeyDisabledError:

          CMEKKeyNetworkBlockedError:

          CMEKNotApprovedError:

          CompactionBlockAmbiguousError:

          CompactionBlockMisplacedError:

          CompactionContentMismatchError:

          CompactionIncompleteTurnError:

          CompactionNothingToSummarizeError:

          CompactionSignatureInvalidError:

          CompactionTooManyToolReferencesError:

          CompactionToolChangesMismatchError:

          ImageDimensionsTooLargeError:

          InferenceGeoRequiredError:

          MediaDownloadFailedError:

          MediaProcessingFailedError:

          OrganizationOnHoldError:

          OrganizationURLFetchDisabledError:

          RequestBodyEncodingInvalidError:

          RequestBodyEncodingUnsupportedError:

          RequestJSONValuesLimitExceededError:

          ThreadAlreadyContinuedError:

          ThreadContinueInFlightError:

          ThreadFingerprintMismatchError:

          ThreadUnsupportedRequestError:

          ToolNameConflictError:

          ToolReferenceUnresolvedError:

          UserProfileRequiredError:

          LinkedOrganizationBillingUnavailableError:

          LinkedOrganizationSpendLimitReachedError:

          LinkedBillingRequiredError:

          OrganizationMediaURLsDisabledError:

          UserProfileBillingNotAuthorizedError:

          UserProfileNotBillableError:

          ThreadNotFoundError:

          SkillReadBlockedUndecryptableError:

          RequestBodyTooLargeAfterDecodingError:

          ContractSpendLimitReachedError:

          EnforcedSpendLimitReachedError:

          RampLimitExceededError:

          SchemaCompilationRateLimitExceededError:

          CMEKKeyUnreachableError:

          StorageNotReadyError:

          CompactionUnavailableError:
        """
        params = {
            "max_tokens": max_tokens,
            "messages": messages,
            "model": model,
            "cache_control": cache_control,
            "container": container,
            "diagnostics": diagnostics,
            "inference_geo": inference_geo,
            "metadata": metadata,
            "output_config": output_config,
            "service_tier": service_tier,
            "speed": speed,
            "stop_sequences": stop_sequences,
            "system": system,
            "thinking": thinking,
            "tool_choice": tool_choice,
            "tools": tools,
        }

        headers = {
            "anthropic-user-profile-id": user_profile_id,
            "anthropic-workspace-id": workspace_id,
        }

        if model in DEPRECATED_MODELS:
            warnings.warn(
                f"The model '{model}' is deprecated and will reach end-of-life on {DEPRECATED_MODELS[model]}.\nPlease migrate to a newer model. Visit https://docs.anthropic.com/en/docs/resources/model-deprecations for more information.",
                DeprecationWarning,
                stacklevel=3,
            )

        if model in MODELS_TO_WARN_WITH_THINKING_ENABLED and thinking and thinking["type"] == "enabled":
            warnings.warn(
                f"Using Claude with {model} and 'thinking.type=enabled' is deprecated. Use 'thinking.type=adaptive' instead which results in better model performance in our testing: https://platform.claude.com/docs/en/build-with-claude/adaptive-thinking",
                UserWarning,
                stacklevel=3,
            )

        extra_headers = {
            **strip_not_given(headers),
            _STAINLESS_HELPER_METHOD_HEADER: _HELPER_METHOD_STREAM,
            _STAINLESS_STREAM_HELPER_HEADER: "messages",
            **(extra_headers or {}),
        }

        transformed_output_format: Optional[JSONOutputFormatParam] | NotGiven = not_given

        if is_given(output_format) and output_format is not None:
            if isinstance(output_format, (str, Mapping)):
                raise TypeError(
                    "`output_format` must be a type; pass a schema dict as `output_config={'format': ...}` instead"
                )
            adapted_type: TypeAdapter[ResponseFormatT] = TypeAdapter(output_format)

            try:
                schema = transformed_json_schema(adapted_type)
                transformed_output_format = JSONOutputFormatParam(schema=schema, type="json_schema")
            except pydantic.errors.PydanticSchemaGenerationError as e:
                raise TypeError(
                    (
                        "Could not generate JSON schema for the given `output_format` type. "
                        "Use a type that works with `pydantic.TypeAdapter`"
                    )
                ) from e

        # Merge output_format into output_config
        merged_output_config: OutputConfigParam | Omit = omit
        if is_given(transformed_output_format):
            if is_given(output_config):
                merged_output_config = {**output_config, "format": transformed_output_format}
            else:
                merged_output_config = {"format": transformed_output_format}
        elif is_given(output_config):
            merged_output_config = output_config

        options = make_request_options(
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            span_name="anthropic.messages.create",
            span_route="/v1/messages",
            span_attributes=messages_create_request_attributes,
        )
        make_request = partial(
            self._post,
            "/v1/messages",
            body={**params, "output_config": merged_output_config, "stream": True},
            options=options,
            cast_to=Message,
            stream=True,
            stream_cls=Stream[RawMessageStreamEvent],
        )
        return MessageStreamManager(
            make_request,
            output_format=cast(ResponseFormatT, output_format),
        )


class AsyncMessages(AsyncAPIResource):
    @cached_property
    def batches(self) -> AsyncBatches:
        return AsyncBatches(self._client)

    @cached_property
    def with_raw_response(self) -> AsyncMessagesWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncMessagesWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncMessagesWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncMessagesWithStreamingResponse(self)

    @overload
    async def create(
        self,
        *,
        max_tokens: int,
        messages: Iterable[MessageParam],
        model: ModelParam,
        cache_control: Optional[CacheControlEphemeralParam] | Omit = omit,
        container: Optional[MessageCreateParamsContainerParam] | Omit = omit,
        diagnostics: Optional[DiagnosticsParam] | Omit = omit,
        inference_geo: Optional[str] | Omit = omit,
        metadata: MetadataParam | Omit = omit,
        output_config: OutputConfigParam | Omit = omit,
        service_tier: Literal["auto", "standard_only"] | Omit = omit,
        speed: Optional[Literal["standard", "fast"]] | Omit = omit,
        stop_sequences: SequenceNotStr[str] | Omit = omit,
        stream: Literal[False] | Omit = omit,
        system: Union[str, Iterable[TextBlockParam]] | Omit = omit,
        thinking: ThinkingConfigParam | Omit = omit,
        tool_choice: ToolChoiceParam | Omit = omit,
        tools: Iterable[ToolUnionParam] | Omit = omit,
        user_profile_id: str | Omit = omit,
        workspace_id: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> Message:
        """
        Send a structured list of input messages with text and/or image content, and the
        model will generate the next message in the conversation.

        The Messages API can be used for either single queries or stateless multi-turn
        conversations.

        Learn more about the Messages API in our
        [user guide](https://platform.claude.com/docs/en/get-started)

        Args:
          max_tokens: The maximum number of tokens to generate before stopping.

              Note that our models may stop _before_ reaching this maximum. The limit applies
              to each call to the requested model. A request that uses server tools can call
              the model more than once, so `usage.output_tokens` can exceed `max_tokens`.

              Set to `0` to populate the
              [prompt cache](https://platform.claude.com/docs/en/build-with-claude/prompt-caching#pre-warming-the-cache)
              without generating a response.

              Different models have different maximum values for this parameter. See
              [models](https://platform.claude.com/docs/en/about-claude/models/overview) for
              details.

          messages: Input messages.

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

          model: The model that will complete your prompt.

              See [models](https://docs.anthropic.com/en/docs/models-overview) for additional
              details and options.

          cache_control: Top-level cache control automatically applies a cache_control marker to the last
              cacheable block in the request.

          container: Container identifier for reuse across requests.

          diagnostics: Request-level diagnostics. Supply `previous_message_id` to have the response
              include `diagnostics.cache_miss_reason` explaining any prompt-cache divergence
              from that prior request.

          inference_geo: Specifies the geographic region for inference processing. If not specified, the
              workspace's `default_inference_geo` is used.

          metadata: An object describing metadata about the request.

          output_config: Configuration options for the model's output, such as the output format.

          service_tier: Determines whether to use priority capacity (if available) or standard capacity
              for this request.

              Anthropic offers different levels of service for your API requests. See
              [service-tiers](https://platform.claude.com/docs/en/api/service-tiers) for
              details.

          speed: The inference speed mode for this request. `"fast"` enables high
              output-tokens-per-second inference.

              Some models require the `fast-mode-2026-02-01` beta header when `speed` is
              `"fast"`. See
              [fast mode](https://platform.claude.com/docs/en/build-with-claude/fast-mode) for
              which models.

          stop_sequences: Custom text sequences that will cause the model to stop generating.

              Our models will normally stop when they have naturally completed their turn,
              which will result in a response `stop_reason` of `"end_turn"`.

              If you want the model to stop generating when it encounters custom strings of
              text, you can use the `stop_sequences` parameter. If the model encounters one of
              the custom sequences, the response `stop_reason` value will be `"stop_sequence"`
              and the response `stop_sequence` value will contain the matched stop sequence.

          stream: Whether to incrementally stream the response using server-sent events. When
              `true`, SDKs return a raw event stream.

              In the TypeScript, Python and Ruby SDKs, the recommended way to stream is
              `messages.stream()`. It sets `stream` for you and accumulates the events into
              the final message. See
              [Streaming with SDKs](https://platform.claude.com/docs/en/build-with-claude/streaming#streaming-with-sdks)
              for an example in each language.

          system: System prompt.

              A system prompt is a way of providing context and instructions to Claude, such
              as specifying a particular goal or role. See our
              [guide to system prompts](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices#give-claude-a-role).

          thinking: Configuration for Claude's thinking.

              With `{"type": "adaptive"}`, Claude decides when and how much to think. With
              `{"type": "enabled"}` (manual extended thinking), you set a `budget_tokens` of
              at least 1,024. Thinking tokens count toward your `max_tokens` limit.

              Which `type` values are accepted, and what happens when you omit `thinking`,
              depend on the model. See
              [thinking](https://platform.claude.com/docs/en/build-with-claude/thinking#configuring-thinking)
              for each model's behavior.

          tool_choice: How the model should use the provided tools. The model can use a specific tool,
              any available tool, decide by itself, or not use tools at all.

          tools: Definitions of tools that the model may use.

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

          user_profile_id: The user profile ID to attribute this request to. Use when acting on behalf of a
              party other than your organization.

          workspace_id: Optional header to select the Workspace for this request. The value is a
              Workspace ID (for example, `wrkspc_011CZkZaBF1tNoB5wlCeusgy`).

              Only needed for credentials that can act on more than one Workspace. A
              credential that belongs to a specific Workspace may omit it; if sent, it must
              match that Workspace.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          AvailableToolsLimitExceededError:

          ClaudeCodeKeyCreatorNotMemberError:

          ClaudeCodeVersionTooOldError:

          CMEKKeyDisabledError:

          CMEKKeyNetworkBlockedError:

          CMEKNotApprovedError:

          CompactionBlockAmbiguousError:

          CompactionBlockMisplacedError:

          CompactionContentMismatchError:

          CompactionIncompleteTurnError:

          CompactionNothingToSummarizeError:

          CompactionSignatureInvalidError:

          CompactionTooManyToolReferencesError:

          CompactionToolChangesMismatchError:

          ImageDimensionsTooLargeError:

          InferenceGeoRequiredError:

          MediaDownloadFailedError:

          MediaProcessingFailedError:

          OrganizationOnHoldError:

          OrganizationURLFetchDisabledError:

          RequestBodyEncodingInvalidError:

          RequestBodyEncodingUnsupportedError:

          RequestJSONValuesLimitExceededError:

          ThreadAlreadyContinuedError:

          ThreadContinueInFlightError:

          ThreadFingerprintMismatchError:

          ThreadUnsupportedRequestError:

          ToolNameConflictError:

          ToolReferenceUnresolvedError:

          UserProfileRequiredError:

          LinkedOrganizationBillingUnavailableError:

          LinkedOrganizationSpendLimitReachedError:

          LinkedBillingRequiredError:

          OrganizationMediaURLsDisabledError:

          UserProfileBillingNotAuthorizedError:

          UserProfileNotBillableError:

          ThreadNotFoundError:

          SkillReadBlockedUndecryptableError:

          RequestBodyTooLargeAfterDecodingError:

          ContractSpendLimitReachedError:

          EnforcedSpendLimitReachedError:

          RampLimitExceededError:

          SchemaCompilationRateLimitExceededError:

          CMEKKeyUnreachableError:

          StorageNotReadyError:

          CompactionUnavailableError:
        """
        ...

    @overload
    async def create(
        self,
        *,
        max_tokens: int,
        messages: Iterable[MessageParam],
        model: ModelParam,
        stream: Literal[True],
        cache_control: Optional[CacheControlEphemeralParam] | Omit = omit,
        container: Optional[MessageCreateParamsContainerParam] | Omit = omit,
        diagnostics: Optional[DiagnosticsParam] | Omit = omit,
        inference_geo: Optional[str] | Omit = omit,
        metadata: MetadataParam | Omit = omit,
        output_config: OutputConfigParam | Omit = omit,
        service_tier: Literal["auto", "standard_only"] | Omit = omit,
        speed: Optional[Literal["standard", "fast"]] | Omit = omit,
        stop_sequences: SequenceNotStr[str] | Omit = omit,
        system: Union[str, Iterable[TextBlockParam]] | Omit = omit,
        thinking: ThinkingConfigParam | Omit = omit,
        tool_choice: ToolChoiceParam | Omit = omit,
        tools: Iterable[ToolUnionParam] | Omit = omit,
        user_profile_id: str | Omit = omit,
        workspace_id: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncStream[RawMessageStreamEvent]:
        """
        Send a structured list of input messages with text and/or image content, and the
        model will generate the next message in the conversation.

        The Messages API can be used for either single queries or stateless multi-turn
        conversations.

        Learn more about the Messages API in our
        [user guide](https://platform.claude.com/docs/en/get-started)

        Args:
          max_tokens: The maximum number of tokens to generate before stopping.

              Note that our models may stop _before_ reaching this maximum. The limit applies
              to each call to the requested model. A request that uses server tools can call
              the model more than once, so `usage.output_tokens` can exceed `max_tokens`.

              Set to `0` to populate the
              [prompt cache](https://platform.claude.com/docs/en/build-with-claude/prompt-caching#pre-warming-the-cache)
              without generating a response.

              Different models have different maximum values for this parameter. See
              [models](https://platform.claude.com/docs/en/about-claude/models/overview) for
              details.

          messages: Input messages.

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

          model: The model that will complete your prompt.

              See [models](https://docs.anthropic.com/en/docs/models-overview) for additional
              details and options.

          stream: Whether to incrementally stream the response using server-sent events. When
              `true`, SDKs return a raw event stream.

              In the TypeScript, Python and Ruby SDKs, the recommended way to stream is
              `messages.stream()`. It sets `stream` for you and accumulates the events into
              the final message. See
              [Streaming with SDKs](https://platform.claude.com/docs/en/build-with-claude/streaming#streaming-with-sdks)
              for an example in each language.

          cache_control: Top-level cache control automatically applies a cache_control marker to the last
              cacheable block in the request.

          container: Container identifier for reuse across requests.

          diagnostics: Request-level diagnostics. Supply `previous_message_id` to have the response
              include `diagnostics.cache_miss_reason` explaining any prompt-cache divergence
              from that prior request.

          inference_geo: Specifies the geographic region for inference processing. If not specified, the
              workspace's `default_inference_geo` is used.

          metadata: An object describing metadata about the request.

          output_config: Configuration options for the model's output, such as the output format.

          service_tier: Determines whether to use priority capacity (if available) or standard capacity
              for this request.

              Anthropic offers different levels of service for your API requests. See
              [service-tiers](https://platform.claude.com/docs/en/api/service-tiers) for
              details.

          speed: The inference speed mode for this request. `"fast"` enables high
              output-tokens-per-second inference.

              Some models require the `fast-mode-2026-02-01` beta header when `speed` is
              `"fast"`. See
              [fast mode](https://platform.claude.com/docs/en/build-with-claude/fast-mode) for
              which models.

          stop_sequences: Custom text sequences that will cause the model to stop generating.

              Our models will normally stop when they have naturally completed their turn,
              which will result in a response `stop_reason` of `"end_turn"`.

              If you want the model to stop generating when it encounters custom strings of
              text, you can use the `stop_sequences` parameter. If the model encounters one of
              the custom sequences, the response `stop_reason` value will be `"stop_sequence"`
              and the response `stop_sequence` value will contain the matched stop sequence.

          system: System prompt.

              A system prompt is a way of providing context and instructions to Claude, such
              as specifying a particular goal or role. See our
              [guide to system prompts](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices#give-claude-a-role).

          thinking: Configuration for Claude's thinking.

              With `{"type": "adaptive"}`, Claude decides when and how much to think. With
              `{"type": "enabled"}` (manual extended thinking), you set a `budget_tokens` of
              at least 1,024. Thinking tokens count toward your `max_tokens` limit.

              Which `type` values are accepted, and what happens when you omit `thinking`,
              depend on the model. See
              [thinking](https://platform.claude.com/docs/en/build-with-claude/thinking#configuring-thinking)
              for each model's behavior.

          tool_choice: How the model should use the provided tools. The model can use a specific tool,
              any available tool, decide by itself, or not use tools at all.

          tools: Definitions of tools that the model may use.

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

          user_profile_id: The user profile ID to attribute this request to. Use when acting on behalf of a
              party other than your organization.

          workspace_id: Optional header to select the Workspace for this request. The value is a
              Workspace ID (for example, `wrkspc_011CZkZaBF1tNoB5wlCeusgy`).

              Only needed for credentials that can act on more than one Workspace. A
              credential that belongs to a specific Workspace may omit it; if sent, it must
              match that Workspace.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          AvailableToolsLimitExceededError:

          ClaudeCodeKeyCreatorNotMemberError:

          ClaudeCodeVersionTooOldError:

          CMEKKeyDisabledError:

          CMEKKeyNetworkBlockedError:

          CMEKNotApprovedError:

          CompactionBlockAmbiguousError:

          CompactionBlockMisplacedError:

          CompactionContentMismatchError:

          CompactionIncompleteTurnError:

          CompactionNothingToSummarizeError:

          CompactionSignatureInvalidError:

          CompactionTooManyToolReferencesError:

          CompactionToolChangesMismatchError:

          ImageDimensionsTooLargeError:

          InferenceGeoRequiredError:

          MediaDownloadFailedError:

          MediaProcessingFailedError:

          OrganizationOnHoldError:

          OrganizationURLFetchDisabledError:

          RequestBodyEncodingInvalidError:

          RequestBodyEncodingUnsupportedError:

          RequestJSONValuesLimitExceededError:

          ThreadAlreadyContinuedError:

          ThreadContinueInFlightError:

          ThreadFingerprintMismatchError:

          ThreadUnsupportedRequestError:

          ToolNameConflictError:

          ToolReferenceUnresolvedError:

          UserProfileRequiredError:

          LinkedOrganizationBillingUnavailableError:

          LinkedOrganizationSpendLimitReachedError:

          LinkedBillingRequiredError:

          OrganizationMediaURLsDisabledError:

          UserProfileBillingNotAuthorizedError:

          UserProfileNotBillableError:

          ThreadNotFoundError:

          SkillReadBlockedUndecryptableError:

          RequestBodyTooLargeAfterDecodingError:

          ContractSpendLimitReachedError:

          EnforcedSpendLimitReachedError:

          RampLimitExceededError:

          SchemaCompilationRateLimitExceededError:

          CMEKKeyUnreachableError:

          StorageNotReadyError:

          CompactionUnavailableError:
        """
        ...

    @overload
    async def create(
        self,
        *,
        max_tokens: int,
        messages: Iterable[MessageParam],
        model: ModelParam,
        stream: bool,
        cache_control: Optional[CacheControlEphemeralParam] | Omit = omit,
        container: Optional[MessageCreateParamsContainerParam] | Omit = omit,
        diagnostics: Optional[DiagnosticsParam] | Omit = omit,
        inference_geo: Optional[str] | Omit = omit,
        metadata: MetadataParam | Omit = omit,
        output_config: OutputConfigParam | Omit = omit,
        service_tier: Literal["auto", "standard_only"] | Omit = omit,
        speed: Optional[Literal["standard", "fast"]] | Omit = omit,
        stop_sequences: SequenceNotStr[str] | Omit = omit,
        system: Union[str, Iterable[TextBlockParam]] | Omit = omit,
        thinking: ThinkingConfigParam | Omit = omit,
        tool_choice: ToolChoiceParam | Omit = omit,
        tools: Iterable[ToolUnionParam] | Omit = omit,
        user_profile_id: str | Omit = omit,
        workspace_id: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> Message | AsyncStream[RawMessageStreamEvent]:
        """
        Send a structured list of input messages with text and/or image content, and the
        model will generate the next message in the conversation.

        The Messages API can be used for either single queries or stateless multi-turn
        conversations.

        Learn more about the Messages API in our
        [user guide](https://platform.claude.com/docs/en/get-started)

        Args:
          max_tokens: The maximum number of tokens to generate before stopping.

              Note that our models may stop _before_ reaching this maximum. The limit applies
              to each call to the requested model. A request that uses server tools can call
              the model more than once, so `usage.output_tokens` can exceed `max_tokens`.

              Set to `0` to populate the
              [prompt cache](https://platform.claude.com/docs/en/build-with-claude/prompt-caching#pre-warming-the-cache)
              without generating a response.

              Different models have different maximum values for this parameter. See
              [models](https://platform.claude.com/docs/en/about-claude/models/overview) for
              details.

          messages: Input messages.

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

          model: The model that will complete your prompt.

              See [models](https://docs.anthropic.com/en/docs/models-overview) for additional
              details and options.

          stream: Whether to incrementally stream the response using server-sent events. When
              `true`, SDKs return a raw event stream.

              In the TypeScript, Python and Ruby SDKs, the recommended way to stream is
              `messages.stream()`. It sets `stream` for you and accumulates the events into
              the final message. See
              [Streaming with SDKs](https://platform.claude.com/docs/en/build-with-claude/streaming#streaming-with-sdks)
              for an example in each language.

          cache_control: Top-level cache control automatically applies a cache_control marker to the last
              cacheable block in the request.

          container: Container identifier for reuse across requests.

          diagnostics: Request-level diagnostics. Supply `previous_message_id` to have the response
              include `diagnostics.cache_miss_reason` explaining any prompt-cache divergence
              from that prior request.

          inference_geo: Specifies the geographic region for inference processing. If not specified, the
              workspace's `default_inference_geo` is used.

          metadata: An object describing metadata about the request.

          output_config: Configuration options for the model's output, such as the output format.

          service_tier: Determines whether to use priority capacity (if available) or standard capacity
              for this request.

              Anthropic offers different levels of service for your API requests. See
              [service-tiers](https://platform.claude.com/docs/en/api/service-tiers) for
              details.

          speed: The inference speed mode for this request. `"fast"` enables high
              output-tokens-per-second inference.

              Some models require the `fast-mode-2026-02-01` beta header when `speed` is
              `"fast"`. See
              [fast mode](https://platform.claude.com/docs/en/build-with-claude/fast-mode) for
              which models.

          stop_sequences: Custom text sequences that will cause the model to stop generating.

              Our models will normally stop when they have naturally completed their turn,
              which will result in a response `stop_reason` of `"end_turn"`.

              If you want the model to stop generating when it encounters custom strings of
              text, you can use the `stop_sequences` parameter. If the model encounters one of
              the custom sequences, the response `stop_reason` value will be `"stop_sequence"`
              and the response `stop_sequence` value will contain the matched stop sequence.

          system: System prompt.

              A system prompt is a way of providing context and instructions to Claude, such
              as specifying a particular goal or role. See our
              [guide to system prompts](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices#give-claude-a-role).

          thinking: Configuration for Claude's thinking.

              With `{"type": "adaptive"}`, Claude decides when and how much to think. With
              `{"type": "enabled"}` (manual extended thinking), you set a `budget_tokens` of
              at least 1,024. Thinking tokens count toward your `max_tokens` limit.

              Which `type` values are accepted, and what happens when you omit `thinking`,
              depend on the model. See
              [thinking](https://platform.claude.com/docs/en/build-with-claude/thinking#configuring-thinking)
              for each model's behavior.

          tool_choice: How the model should use the provided tools. The model can use a specific tool,
              any available tool, decide by itself, or not use tools at all.

          tools: Definitions of tools that the model may use.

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

          user_profile_id: The user profile ID to attribute this request to. Use when acting on behalf of a
              party other than your organization.

          workspace_id: Optional header to select the Workspace for this request. The value is a
              Workspace ID (for example, `wrkspc_011CZkZaBF1tNoB5wlCeusgy`).

              Only needed for credentials that can act on more than one Workspace. A
              credential that belongs to a specific Workspace may omit it; if sent, it must
              match that Workspace.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          AvailableToolsLimitExceededError:

          ClaudeCodeKeyCreatorNotMemberError:

          ClaudeCodeVersionTooOldError:

          CMEKKeyDisabledError:

          CMEKKeyNetworkBlockedError:

          CMEKNotApprovedError:

          CompactionBlockAmbiguousError:

          CompactionBlockMisplacedError:

          CompactionContentMismatchError:

          CompactionIncompleteTurnError:

          CompactionNothingToSummarizeError:

          CompactionSignatureInvalidError:

          CompactionTooManyToolReferencesError:

          CompactionToolChangesMismatchError:

          ImageDimensionsTooLargeError:

          InferenceGeoRequiredError:

          MediaDownloadFailedError:

          MediaProcessingFailedError:

          OrganizationOnHoldError:

          OrganizationURLFetchDisabledError:

          RequestBodyEncodingInvalidError:

          RequestBodyEncodingUnsupportedError:

          RequestJSONValuesLimitExceededError:

          ThreadAlreadyContinuedError:

          ThreadContinueInFlightError:

          ThreadFingerprintMismatchError:

          ThreadUnsupportedRequestError:

          ToolNameConflictError:

          ToolReferenceUnresolvedError:

          UserProfileRequiredError:

          LinkedOrganizationBillingUnavailableError:

          LinkedOrganizationSpendLimitReachedError:

          LinkedBillingRequiredError:

          OrganizationMediaURLsDisabledError:

          UserProfileBillingNotAuthorizedError:

          UserProfileNotBillableError:

          ThreadNotFoundError:

          SkillReadBlockedUndecryptableError:

          RequestBodyTooLargeAfterDecodingError:

          ContractSpendLimitReachedError:

          EnforcedSpendLimitReachedError:

          RampLimitExceededError:

          SchemaCompilationRateLimitExceededError:

          CMEKKeyUnreachableError:

          StorageNotReadyError:

          CompactionUnavailableError:
        """
        ...

    @required_args(["max_tokens", "messages", "model"], ["max_tokens", "messages", "model", "stream"])
    async def create(
        self,
        *,
        max_tokens: int,
        messages: Iterable[MessageParam],
        model: ModelParam,
        cache_control: Optional[CacheControlEphemeralParam] | Omit = omit,
        container: Optional[MessageCreateParamsContainerParam] | Omit = omit,
        diagnostics: Optional[DiagnosticsParam] | Omit = omit,
        inference_geo: Optional[str] | Omit = omit,
        metadata: MetadataParam | Omit = omit,
        output_config: OutputConfigParam | Omit = omit,
        service_tier: Literal["auto", "standard_only"] | Omit = omit,
        speed: Optional[Literal["standard", "fast"]] | Omit = omit,
        stop_sequences: SequenceNotStr[str] | Omit = omit,
        stream: Literal[False] | Literal[True] | Omit = omit,
        system: Union[str, Iterable[TextBlockParam]] | Omit = omit,
        thinking: ThinkingConfigParam | Omit = omit,
        tool_choice: ToolChoiceParam | Omit = omit,
        tools: Iterable[ToolUnionParam] | Omit = omit,
        user_profile_id: str | Omit = omit,
        workspace_id: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> Message | AsyncStream[RawMessageStreamEvent]:
        if not stream and not is_given(timeout) and self._client.timeout == DEFAULT_TIMEOUT:
            timeout = self._client._calculate_nonstreaming_timeout(
                max_tokens, MODEL_NONSTREAMING_TOKENS.get(model, None)
            )

        if model in DEPRECATED_MODELS:
            warnings.warn(
                f"The model '{model}' is deprecated and will reach end-of-life on {DEPRECATED_MODELS[model]}.\nPlease migrate to a newer model. Visit https://docs.anthropic.com/en/docs/resources/model-deprecations for more information.",
                DeprecationWarning,
                stacklevel=3,
            )

        if model in MODELS_TO_WARN_WITH_THINKING_ENABLED and thinking and thinking["type"] == "enabled":
            warnings.warn(
                f"Using Claude with {model} and 'thinking.type=enabled' is deprecated. Use 'thinking.type=adaptive' instead which results in better model performance in our testing: https://platform.claude.com/docs/en/build-with-claude/adaptive-thinking",
                UserWarning,
                stacklevel=3,
            )

        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-user-profile-id": user_profile_id,
                    "anthropic-workspace-id": workspace_id,
                }
            ),
            **(extra_headers or {}),
        }
        return await self._post(
            "/v1/messages",
            body={
                "max_tokens": max_tokens,
                "messages": messages,
                "model": model,
                "cache_control": cache_control,
                "container": container,
                "diagnostics": diagnostics,
                "inference_geo": inference_geo,
                "metadata": metadata,
                "output_config": output_config,
                "service_tier": service_tier,
                "speed": speed,
                "stop_sequences": stop_sequences,
                "stream": stream,
                "system": system,
                "thinking": thinking,
                "tool_choice": tool_choice,
                "tools": tools,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                span_name="anthropic.messages.create",
                span_route="/v1/messages",
                span_attributes=messages_create_request_attributes,
            ),
            cast_to=Message,
            stream=stream or False,
            stream_cls=AsyncStream[RawMessageStreamEvent],
        )

    async def count_tokens(
        self,
        *,
        messages: Iterable[MessageParam],
        model: ModelParam,
        cache_control: Optional[CacheControlEphemeralParam] | Omit = omit,
        output_config: OutputConfigParam | Omit = omit,
        output_format: Optional[type] | Omit = omit,
        speed: Optional[Literal["standard", "fast"]] | Omit = omit,
        system: Union[str, Iterable[TextBlockParam]] | Omit = omit,
        thinking: ThinkingConfigParam | Omit = omit,
        tool_choice: ToolChoiceParam | Omit = omit,
        tools: Iterable[MessageCountTokensToolParam] | Omit = omit,
        user_profile_id: str | Omit = omit,
        workspace_id: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> MessageTokensCount:
        """
        Count the number of tokens in a Message.

        The Token Count API can be used to count the number of tokens in a Message,
        including tools, images, and documents, without creating it.

        Learn more about token counting in our
        [user guide](https://platform.claude.com/docs/en/build-with-claude/token-counting)

        Args:
          messages: Input messages.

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

          model: The model that will complete your prompt.

              See [models](https://docs.anthropic.com/en/docs/models-overview) for additional
              details and options.

          cache_control: Top-level cache control automatically applies a cache_control marker to the last
              cacheable block in the request.

          output_config: Configuration options for the model's output, such as the output format.

          speed: The inference speed mode for this request. `"fast"` enables high
              output-tokens-per-second inference.

              Some models require the `fast-mode-2026-02-01` beta header when `speed` is
              `"fast"`. See
              [fast mode](https://platform.claude.com/docs/en/build-with-claude/fast-mode) for
              which models.

          system: System prompt.

              A system prompt is a way of providing context and instructions to Claude, such
              as specifying a particular goal or role. See our
              [guide to system prompts](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices#give-claude-a-role).

          thinking: Configuration for Claude's thinking.

              With `{"type": "adaptive"}`, Claude decides when and how much to think. With
              `{"type": "enabled"}` (manual extended thinking), you set a `budget_tokens` of
              at least 1,024. Thinking tokens count toward your `max_tokens` limit.

              Which `type` values are accepted, and what happens when you omit `thinking`,
              depend on the model. See
              [thinking](https://platform.claude.com/docs/en/build-with-claude/thinking#configuring-thinking)
              for each model's behavior.

          tool_choice: How the model should use the provided tools. The model can use a specific tool,
              any available tool, decide by itself, or not use tools at all.

          tools: Definitions of tools that the model may use.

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

          user_profile_id: The user profile ID to attribute this request to. Use when acting on behalf of a
              party other than your organization.

          workspace_id: Optional header to select the Workspace for this request. The value is a
              Workspace ID (for example, `wrkspc_011CZkZaBF1tNoB5wlCeusgy`).

              Only needed for credentials that can act on more than one Workspace. A
              credential that belongs to a specific Workspace may omit it; if sent, it must
              match that Workspace.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          AvailableToolsLimitExceededError:

          ClaudeCodeKeyCreatorNotMemberError:

          CompactionBlockAmbiguousError:

          CompactionBlockMisplacedError:

          CompactionContentMismatchError:

          CompactionNothingToSummarizeError:

          CompactionSignatureInvalidError:

          CompactionToolChangesMismatchError:

          DocumentTextLimitExceededError:

          MediaProcessingFailedError:

          OrganizationOnHoldError:

          OrganizationURLFetchDisabledError:

          RequestBodyEncodingInvalidError:

          RequestBodyEncodingUnsupportedError:

          RequestJSONValuesLimitExceededError:

          ToolNameConflictError:

          ToolReferenceUnresolvedError:

          OrganizationMediaURLsDisabledError:

          RequestBodyTooLargeAfterDecodingError:

          EnforcedSpendLimitReachedError:

          CompactionUnavailableError:
        """
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-user-profile-id": user_profile_id,
                    "anthropic-workspace-id": workspace_id,
                }
            ),
            **(extra_headers or {}),
        }

        # Transform output_format if provided
        transformed_output_format: Optional[JSONOutputFormatParam] | NotGiven = not_given

        if is_given(output_format) and output_format is not None:
            if isinstance(output_format, (str, Mapping)):
                raise TypeError(
                    "`output_format` must be a type; pass a schema dict as `output_config={'format': ...}` instead"
                )
            adapted_type: TypeAdapter[type] = TypeAdapter(output_format)

            try:
                schema = transformed_json_schema(adapted_type)
                transformed_output_format = JSONOutputFormatParam(schema=schema, type="json_schema")
            except pydantic.errors.PydanticSchemaGenerationError as e:
                raise TypeError(
                    (
                        "Could not generate JSON schema for the given `output_format` type. "
                        "Use a type that works with `pydantic.TypeAdapter`"
                    )
                ) from e

        # Merge output_format into output_config
        merged_output_config: OutputConfigParam | Omit = omit
        if is_given(transformed_output_format):
            if is_given(output_config):
                merged_output_config = {**output_config, "format": transformed_output_format}
            else:
                merged_output_config = {"format": transformed_output_format}
        elif is_given(output_config):
            merged_output_config = output_config

        return await self._post(
            "/v1/messages/count_tokens",
            body={
                "messages": messages,
                "model": model,
                "cache_control": cache_control,
                "output_config": merged_output_config,
                "speed": speed,
                "system": system,
                "thinking": thinking,
                "tool_choice": tool_choice,
                "tools": tools,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                span_name="anthropic.messages.count_tokens",
                span_route="/v1/messages/count_tokens",
            ),
            cast_to=MessageTokensCount,
        )

    async def parse(
        self,
        *,
        max_tokens: int,
        messages: Iterable[MessageParam],
        model: ModelParam,
        cache_control: Optional[CacheControlEphemeralParam] | Omit = omit,
        container: Optional[MessageCreateParamsContainerParam] | Omit = omit,
        diagnostics: Optional[DiagnosticsParam] | Omit = omit,
        inference_geo: Optional[str] | Omit = omit,
        metadata: MetadataParam | Omit = omit,
        output_config: OutputConfigParam | Omit = omit,
        service_tier: Literal["auto", "standard_only"] | Omit = omit,
        speed: Optional[Literal["standard", "fast"]] | Omit = omit,
        stop_sequences: SequenceNotStr[str] | Omit = omit,
        system: Union[str, Iterable[TextBlockParam]] | Omit = omit,
        thinking: ThinkingConfigParam | Omit = omit,
        tool_choice: ToolChoiceParam | Omit = omit,
        tools: Iterable[ToolUnionParam] | Omit = omit,
        user_profile_id: str | Omit = omit,
        workspace_id: str | Omit = omit,
        output_format: Optional[type[ResponseFormatT]] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> ParsedMessage[ResponseFormatT]:
        """
        Creates a message the same way `create` does, and parses the response text into
        the `output_format` type.

        Pass a type, such as a Pydantic model, as `output_format` to send its JSON
        schema as `output_config.format` and get the result as `parsed_output`.

        Args:
          max_tokens: The maximum number of tokens to generate before stopping.

              Note that our models may stop _before_ reaching this maximum. The limit applies
              to each call to the requested model. A request that uses server tools can call
              the model more than once, so `usage.output_tokens` can exceed `max_tokens`.

              Set to `0` to populate the
              [prompt cache](https://platform.claude.com/docs/en/build-with-claude/prompt-caching#pre-warming-the-cache)
              without generating a response.

              Different models have different maximum values for this parameter. See
              [models](https://platform.claude.com/docs/en/about-claude/models/overview) for
              details.

          messages: Input messages.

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

          model: The model that will complete your prompt.

              See [models](https://docs.anthropic.com/en/docs/models-overview) for additional
              details and options.

          cache_control: Top-level cache control automatically applies a cache_control marker to the last
              cacheable block in the request.

          container: Container identifier for reuse across requests.

          diagnostics: Request-level diagnostics. Supply `previous_message_id` to have the response
              include `diagnostics.cache_miss_reason` explaining any prompt-cache divergence
              from that prior request.

          inference_geo: Specifies the geographic region for inference processing. If not specified, the
              workspace's `default_inference_geo` is used.

          metadata: An object describing metadata about the request.

          output_config: Configuration options for the model's output, such as the output format.

          service_tier: Determines whether to use priority capacity (if available) or standard capacity
              for this request.

              Anthropic offers different levels of service for your API requests. See
              [service-tiers](https://platform.claude.com/docs/en/api/service-tiers) for
              details.

          speed: The inference speed mode for this request. `"fast"` enables high
              output-tokens-per-second inference.

              Some models require the `fast-mode-2026-02-01` beta header when `speed` is
              `"fast"`. See
              [fast mode](https://platform.claude.com/docs/en/build-with-claude/fast-mode) for
              which models.

          stop_sequences: Custom text sequences that will cause the model to stop generating.

              Our models will normally stop when they have naturally completed their turn,
              which will result in a response `stop_reason` of `"end_turn"`.

              If you want the model to stop generating when it encounters custom strings of
              text, you can use the `stop_sequences` parameter. If the model encounters one of
              the custom sequences, the response `stop_reason` value will be `"stop_sequence"`
              and the response `stop_sequence` value will contain the matched stop sequence.

          system: System prompt.

              A system prompt is a way of providing context and instructions to Claude, such
              as specifying a particular goal or role. See our
              [guide to system prompts](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices#give-claude-a-role).

          thinking: Configuration for Claude's thinking.

              With `{"type": "adaptive"}`, Claude decides when and how much to think. With
              `{"type": "enabled"}` (manual extended thinking), you set a `budget_tokens` of
              at least 1,024. Thinking tokens count toward your `max_tokens` limit.

              Which `type` values are accepted, and what happens when you omit `thinking`,
              depend on the model. See
              [thinking](https://platform.claude.com/docs/en/build-with-claude/thinking#configuring-thinking)
              for each model's behavior.

          tool_choice: How the model should use the provided tools. The model can use a specific tool,
              any available tool, decide by itself, or not use tools at all.

          tools: Definitions of tools that the model may use.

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

          user_profile_id: The user profile ID to attribute this request to. Use when acting on behalf of a
              party other than your organization.

          workspace_id: Optional header to select the Workspace for this request. The value is a
              Workspace ID (for example, `wrkspc_011CZkZaBF1tNoB5wlCeusgy`).

              Only needed for credentials that can act on more than one Workspace. A
              credential that belongs to a specific Workspace may omit it; if sent, it must
              match that Workspace.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          AvailableToolsLimitExceededError:

          ClaudeCodeKeyCreatorNotMemberError:

          ClaudeCodeVersionTooOldError:

          CMEKKeyDisabledError:

          CMEKKeyNetworkBlockedError:

          CMEKNotApprovedError:

          CompactionBlockAmbiguousError:

          CompactionBlockMisplacedError:

          CompactionContentMismatchError:

          CompactionIncompleteTurnError:

          CompactionNothingToSummarizeError:

          CompactionSignatureInvalidError:

          CompactionTooManyToolReferencesError:

          CompactionToolChangesMismatchError:

          ImageDimensionsTooLargeError:

          InferenceGeoRequiredError:

          MediaDownloadFailedError:

          MediaProcessingFailedError:

          OrganizationOnHoldError:

          OrganizationURLFetchDisabledError:

          RequestBodyEncodingInvalidError:

          RequestBodyEncodingUnsupportedError:

          RequestJSONValuesLimitExceededError:

          ThreadAlreadyContinuedError:

          ThreadContinueInFlightError:

          ThreadFingerprintMismatchError:

          ThreadUnsupportedRequestError:

          ToolNameConflictError:

          ToolReferenceUnresolvedError:

          UserProfileRequiredError:

          LinkedOrganizationBillingUnavailableError:

          LinkedOrganizationSpendLimitReachedError:

          LinkedBillingRequiredError:

          OrganizationMediaURLsDisabledError:

          UserProfileBillingNotAuthorizedError:

          UserProfileNotBillableError:

          ThreadNotFoundError:

          SkillReadBlockedUndecryptableError:

          RequestBodyTooLargeAfterDecodingError:

          ContractSpendLimitReachedError:

          EnforcedSpendLimitReachedError:

          RampLimitExceededError:

          SchemaCompilationRateLimitExceededError:

          CMEKKeyUnreachableError:

          StorageNotReadyError:

          CompactionUnavailableError:
        """
        params = {
            "max_tokens": max_tokens,
            "messages": messages,
            "model": model,
            "cache_control": cache_control,
            "container": container,
            "diagnostics": diagnostics,
            "inference_geo": inference_geo,
            "metadata": metadata,
            "output_config": output_config,
            "service_tier": service_tier,
            "speed": speed,
            "stop_sequences": stop_sequences,
            "system": system,
            "thinking": thinking,
            "tool_choice": tool_choice,
            "tools": tools,
        }

        headers = {
            "anthropic-user-profile-id": user_profile_id,
            "anthropic-workspace-id": workspace_id,
        }

        if not is_given(timeout) and self._client.timeout == DEFAULT_TIMEOUT:
            timeout = self._client._calculate_nonstreaming_timeout(
                max_tokens, MODEL_NONSTREAMING_TOKENS.get(model, None)
            )

        if model in DEPRECATED_MODELS:
            warnings.warn(
                f"The model '{model}' is deprecated and will reach end-of-life on {DEPRECATED_MODELS[model]}.\nPlease migrate to a newer model. Visit https://docs.anthropic.com/en/docs/resources/model-deprecations for more information.",
                DeprecationWarning,
                stacklevel=3,
            )

        if model in MODELS_TO_WARN_WITH_THINKING_ENABLED and thinking and thinking["type"] == "enabled":
            warnings.warn(
                f"Using Claude with {model} and 'thinking.type=enabled' is deprecated. Use 'thinking.type=adaptive' instead which results in better model performance in our testing: https://platform.claude.com/docs/en/build-with-claude/adaptive-thinking",
                UserWarning,
                stacklevel=3,
            )

        extra_headers = merge_headers(
            _helper_header("messages.parse"),
            strip_not_given(headers),
            extra_headers or {},
        )

        transformed_output_format: Optional[JSONOutputFormatParam] | NotGiven = not_given

        if is_given(output_format) and output_format is not None:
            if isinstance(output_format, (str, Mapping)):
                raise TypeError(
                    "`output_format` must be a type; pass a schema dict as `output_config={'format': ...}` instead"
                )
            adapted_type: TypeAdapter[ResponseFormatT] = TypeAdapter(output_format)

            try:
                schema = transformed_json_schema(adapted_type)
                transformed_output_format = JSONOutputFormatParam(schema=schema, type="json_schema")
            except pydantic.errors.PydanticSchemaGenerationError as e:
                raise TypeError(
                    (
                        "Could not generate JSON schema for the given `output_format` type. "
                        "Use a type that works with `pydantic.TypeAdapter`"
                    )
                ) from e

        def parser(response: Message) -> ParsedMessage[ResponseFormatT]:
            return parse_response(
                response=response,
                output_format=cast(
                    ResponseFormatT,
                    output_format if is_given(output_format) and output_format is not None else not_given,
                ),
            )

        # Merge output_format into output_config
        merged_output_config: OutputConfigParam | Omit = omit
        if is_given(transformed_output_format):
            if is_given(output_config):
                merged_output_config = {**output_config, "format": transformed_output_format}
            else:
                merged_output_config = {"format": transformed_output_format}
        elif is_given(output_config):
            merged_output_config = output_config

        options = make_request_options(
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            span_name="anthropic.messages.create",
            span_route="/v1/messages",
            span_attributes=messages_create_request_attributes,
            post_parser=parser,
        )
        return await self._post(
            "/v1/messages",
            body={**params, "output_config": merged_output_config},
            options=options,
            cast_to=cast("Type[ParsedMessage[ResponseFormatT]]", Message),
            stream=False,
        )

    def stream(
        self,
        *,
        max_tokens: int,
        messages: Iterable[MessageParam],
        model: ModelParam,
        cache_control: Optional[CacheControlEphemeralParam] | Omit = omit,
        container: Optional[MessageCreateParamsContainerParam] | Omit = omit,
        diagnostics: Optional[DiagnosticsParam] | Omit = omit,
        inference_geo: Optional[str] | Omit = omit,
        metadata: MetadataParam | Omit = omit,
        output_config: OutputConfigParam | Omit = omit,
        service_tier: Literal["auto", "standard_only"] | Omit = omit,
        speed: Optional[Literal["standard", "fast"]] | Omit = omit,
        stop_sequences: SequenceNotStr[str] | Omit = omit,
        system: Union[str, Iterable[TextBlockParam]] | Omit = omit,
        thinking: ThinkingConfigParam | Omit = omit,
        tool_choice: ToolChoiceParam | Omit = omit,
        tools: Iterable[ToolUnionParam] | Omit = omit,
        user_profile_id: str | Omit = omit,
        workspace_id: str | Omit = omit,
        output_format: Optional[type[ResponseFormatT]] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncMessageStreamManager[ResponseFormatT]:
        """
        Streams a message through a MessageStream, which accumulates the streamed events
        and parses tool inputs and structured output.

        Pass a type, such as a Pydantic model, as `output_format` to send its JSON
        schema as `output_config.format` and get the result as `parsed_output`.

        Args:
          max_tokens: The maximum number of tokens to generate before stopping.

              Note that our models may stop _before_ reaching this maximum. The limit applies
              to each call to the requested model. A request that uses server tools can call
              the model more than once, so `usage.output_tokens` can exceed `max_tokens`.

              Set to `0` to populate the
              [prompt cache](https://platform.claude.com/docs/en/build-with-claude/prompt-caching#pre-warming-the-cache)
              without generating a response.

              Different models have different maximum values for this parameter. See
              [models](https://platform.claude.com/docs/en/about-claude/models/overview) for
              details.

          messages: Input messages.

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

          model: The model that will complete your prompt.

              See [models](https://docs.anthropic.com/en/docs/models-overview) for additional
              details and options.

          cache_control: Top-level cache control automatically applies a cache_control marker to the last
              cacheable block in the request.

          container: Container identifier for reuse across requests.

          diagnostics: Request-level diagnostics. Supply `previous_message_id` to have the response
              include `diagnostics.cache_miss_reason` explaining any prompt-cache divergence
              from that prior request.

          inference_geo: Specifies the geographic region for inference processing. If not specified, the
              workspace's `default_inference_geo` is used.

          metadata: An object describing metadata about the request.

          output_config: Configuration options for the model's output, such as the output format.

          service_tier: Determines whether to use priority capacity (if available) or standard capacity
              for this request.

              Anthropic offers different levels of service for your API requests. See
              [service-tiers](https://platform.claude.com/docs/en/api/service-tiers) for
              details.

          speed: The inference speed mode for this request. `"fast"` enables high
              output-tokens-per-second inference.

              Some models require the `fast-mode-2026-02-01` beta header when `speed` is
              `"fast"`. See
              [fast mode](https://platform.claude.com/docs/en/build-with-claude/fast-mode) for
              which models.

          stop_sequences: Custom text sequences that will cause the model to stop generating.

              Our models will normally stop when they have naturally completed their turn,
              which will result in a response `stop_reason` of `"end_turn"`.

              If you want the model to stop generating when it encounters custom strings of
              text, you can use the `stop_sequences` parameter. If the model encounters one of
              the custom sequences, the response `stop_reason` value will be `"stop_sequence"`
              and the response `stop_sequence` value will contain the matched stop sequence.

          system: System prompt.

              A system prompt is a way of providing context and instructions to Claude, such
              as specifying a particular goal or role. See our
              [guide to system prompts](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices#give-claude-a-role).

          thinking: Configuration for Claude's thinking.

              With `{"type": "adaptive"}`, Claude decides when and how much to think. With
              `{"type": "enabled"}` (manual extended thinking), you set a `budget_tokens` of
              at least 1,024. Thinking tokens count toward your `max_tokens` limit.

              Which `type` values are accepted, and what happens when you omit `thinking`,
              depend on the model. See
              [thinking](https://platform.claude.com/docs/en/build-with-claude/thinking#configuring-thinking)
              for each model's behavior.

          tool_choice: How the model should use the provided tools. The model can use a specific tool,
              any available tool, decide by itself, or not use tools at all.

          tools: Definitions of tools that the model may use.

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

          user_profile_id: The user profile ID to attribute this request to. Use when acting on behalf of a
              party other than your organization.

          workspace_id: Optional header to select the Workspace for this request. The value is a
              Workspace ID (for example, `wrkspc_011CZkZaBF1tNoB5wlCeusgy`).

              Only needed for credentials that can act on more than one Workspace. A
              credential that belongs to a specific Workspace may omit it; if sent, it must
              match that Workspace.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

        Raises:
          AvailableToolsLimitExceededError:

          ClaudeCodeKeyCreatorNotMemberError:

          ClaudeCodeVersionTooOldError:

          CMEKKeyDisabledError:

          CMEKKeyNetworkBlockedError:

          CMEKNotApprovedError:

          CompactionBlockAmbiguousError:

          CompactionBlockMisplacedError:

          CompactionContentMismatchError:

          CompactionIncompleteTurnError:

          CompactionNothingToSummarizeError:

          CompactionSignatureInvalidError:

          CompactionTooManyToolReferencesError:

          CompactionToolChangesMismatchError:

          ImageDimensionsTooLargeError:

          InferenceGeoRequiredError:

          MediaDownloadFailedError:

          MediaProcessingFailedError:

          OrganizationOnHoldError:

          OrganizationURLFetchDisabledError:

          RequestBodyEncodingInvalidError:

          RequestBodyEncodingUnsupportedError:

          RequestJSONValuesLimitExceededError:

          ThreadAlreadyContinuedError:

          ThreadContinueInFlightError:

          ThreadFingerprintMismatchError:

          ThreadUnsupportedRequestError:

          ToolNameConflictError:

          ToolReferenceUnresolvedError:

          UserProfileRequiredError:

          LinkedOrganizationBillingUnavailableError:

          LinkedOrganizationSpendLimitReachedError:

          LinkedBillingRequiredError:

          OrganizationMediaURLsDisabledError:

          UserProfileBillingNotAuthorizedError:

          UserProfileNotBillableError:

          ThreadNotFoundError:

          SkillReadBlockedUndecryptableError:

          RequestBodyTooLargeAfterDecodingError:

          ContractSpendLimitReachedError:

          EnforcedSpendLimitReachedError:

          RampLimitExceededError:

          SchemaCompilationRateLimitExceededError:

          CMEKKeyUnreachableError:

          StorageNotReadyError:

          CompactionUnavailableError:
        """
        params = {
            "max_tokens": max_tokens,
            "messages": messages,
            "model": model,
            "cache_control": cache_control,
            "container": container,
            "diagnostics": diagnostics,
            "inference_geo": inference_geo,
            "metadata": metadata,
            "output_config": output_config,
            "service_tier": service_tier,
            "speed": speed,
            "stop_sequences": stop_sequences,
            "system": system,
            "thinking": thinking,
            "tool_choice": tool_choice,
            "tools": tools,
        }

        headers = {
            "anthropic-user-profile-id": user_profile_id,
            "anthropic-workspace-id": workspace_id,
        }

        if model in DEPRECATED_MODELS:
            warnings.warn(
                f"The model '{model}' is deprecated and will reach end-of-life on {DEPRECATED_MODELS[model]}.\nPlease migrate to a newer model. Visit https://docs.anthropic.com/en/docs/resources/model-deprecations for more information.",
                DeprecationWarning,
                stacklevel=3,
            )

        if model in MODELS_TO_WARN_WITH_THINKING_ENABLED and thinking and thinking["type"] == "enabled":
            warnings.warn(
                f"Using Claude with {model} and 'thinking.type=enabled' is deprecated. Use 'thinking.type=adaptive' instead which results in better model performance in our testing: https://platform.claude.com/docs/en/build-with-claude/adaptive-thinking",
                UserWarning,
                stacklevel=3,
            )

        extra_headers = {
            **strip_not_given(headers),
            _STAINLESS_HELPER_METHOD_HEADER: _HELPER_METHOD_STREAM,
            _STAINLESS_STREAM_HELPER_HEADER: "messages",
            **(extra_headers or {}),
        }

        transformed_output_format: Optional[JSONOutputFormatParam] | NotGiven = not_given

        if is_given(output_format) and output_format is not None:
            if isinstance(output_format, (str, Mapping)):
                raise TypeError(
                    "`output_format` must be a type; pass a schema dict as `output_config={'format': ...}` instead"
                )
            adapted_type: TypeAdapter[ResponseFormatT] = TypeAdapter(output_format)

            try:
                schema = transformed_json_schema(adapted_type)
                transformed_output_format = JSONOutputFormatParam(schema=schema, type="json_schema")
            except pydantic.errors.PydanticSchemaGenerationError as e:
                raise TypeError(
                    (
                        "Could not generate JSON schema for the given `output_format` type. "
                        "Use a type that works with `pydantic.TypeAdapter`"
                    )
                ) from e

        # Merge output_format into output_config
        merged_output_config: OutputConfigParam | Omit = omit
        if is_given(transformed_output_format):
            if is_given(output_config):
                merged_output_config = {**output_config, "format": transformed_output_format}
            else:
                merged_output_config = {"format": transformed_output_format}
        elif is_given(output_config):
            merged_output_config = output_config

        options = make_request_options(
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            span_name="anthropic.messages.create",
            span_route="/v1/messages",
            span_attributes=messages_create_request_attributes,
        )
        request = self._post(
            "/v1/messages",
            body={**params, "output_config": merged_output_config, "stream": True},
            options=options,
            cast_to=Message,
            stream=True,
            stream_cls=AsyncStream[RawMessageStreamEvent],
        )
        return AsyncMessageStreamManager(
            request,
            output_format=cast(ResponseFormatT, output_format),
        )


class MessagesWithRawResponse:
    def __init__(self, messages: Messages) -> None:
        self._messages = messages

        self.create = to_raw_response_wrapper(
            messages.create,
        )
        self.count_tokens = to_raw_response_wrapper(
            messages.count_tokens,
        )

    @cached_property
    def batches(self) -> BatchesWithRawResponse:
        return BatchesWithRawResponse(self._messages.batches)


class AsyncMessagesWithRawResponse:
    def __init__(self, messages: AsyncMessages) -> None:
        self._messages = messages

        self.create = async_to_raw_response_wrapper(
            messages.create,
        )
        self.count_tokens = async_to_raw_response_wrapper(
            messages.count_tokens,
        )

    @cached_property
    def batches(self) -> AsyncBatchesWithRawResponse:
        return AsyncBatchesWithRawResponse(self._messages.batches)


class MessagesWithStreamingResponse:
    def __init__(self, messages: Messages) -> None:
        self._messages = messages

        self.create = to_streamed_response_wrapper(
            messages.create,
        )
        self.count_tokens = to_streamed_response_wrapper(
            messages.count_tokens,
        )

    @cached_property
    def batches(self) -> BatchesWithStreamingResponse:
        return BatchesWithStreamingResponse(self._messages.batches)


class AsyncMessagesWithStreamingResponse:
    def __init__(self, messages: AsyncMessages) -> None:
        self._messages = messages

        self.create = async_to_streamed_response_wrapper(
            messages.create,
        )
        self.count_tokens = async_to_streamed_response_wrapper(
            messages.count_tokens,
        )

    @cached_property
    def batches(self) -> AsyncBatchesWithStreamingResponse:
        return AsyncBatchesWithStreamingResponse(self._messages.batches)
