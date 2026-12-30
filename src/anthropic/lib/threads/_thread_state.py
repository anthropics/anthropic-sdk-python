from __future__ import annotations

import copy
import logging
from typing import Generic, cast
from collections.abc import Mapping, Iterable, Iterator, Sequence, Collection
from typing_extensions import Literal, get_args

import pydantic

from ._params import (
    THREAD_FIELDS,
    ThreadFields,
    ThreadParams,
    RunnableToolT,
    TurnOverrides,
    RequestOptions,
    CreateArguments,
    UnsupportedRequestBehavior,
    given,
    override_fields,
    override_request_options,
)
from ..._types import Omit, NotGiven, omit, not_given
from ..._utils import is_dict, is_list
from ..._compat import model_copy
from ..._models import construct_type_unchecked
from ...types.beta import BetaMessage, BetaContentBlock, BetaMessageParam, BetaMessageThreadParam
from .._resumption import (
    sent_token,
    sends_token,
    join_last_turn,
    container_id_of,
    resumption_token,
    with_container_id,
    enables_resumption,
)
from ..._exceptions import AnthropicError, APIStatusError
from ..._base_client import build_headers, merge_headers, _append_header_value
from ..._utils._json import is_sent_as_list, openapi_model_dump
from .._parse._transform import merge_output_config, to_json_output_format
from .._stainless_helpers import (
    HELPER_METHOD_STREAM,
    STAINLESS_HELPER_METHOD_HEADER,
    STAINLESS_STREAM_HELPER_HEADER,
    helper_header,
)
from ..tools._tool_dispatch import tool_registry
from ..tools._beta_functions import (
    BetaFunctionTool,
    BetaAsyncFunctionTool,
    BetaBuiltinFunctionTool,
    BetaAsyncBuiltinFunctionTool,
)
from ...types.beta.parsed_beta_message import ResponseFormatT
from ...types.beta.beta_tool_union_param import BetaToolUnionParam
from ...types.beta.message_create_params import ParseMessageCreateParamsBase

log = logging.getLogger(__name__)


class ThreadState(Generic[RunnableToolT, ResponseFormatT]):
    """A thread's local view of the conversation: the full history, which part of it the server holds and which
    reply the next turn continues from, the request fields for the next turn, and the turn in flight, if any.

    Sends nothing itself: it assembles each turn's `create()` arguments and records what the reply changes.
    """

    def __init__(
        self,
        *,
        params: ParseMessageCreateParamsBase[ResponseFormatT],
        options: RequestOptions,
        threading: bool,
        unsupported_request_behavior: UnsupportedRequestBehavior,
    ) -> None:
        self.options = options
        # Kept apart from `options`, so that no later `extra_headers` can drop it.
        self._helper_headers = helper_header("message-thread") if threading else {}
        self.unsupported_request_behavior: UnsupportedRequestBehavior = unsupported_request_behavior
        # The tools as given, `@beta_tool` functions included, and the runnable ones by name. `_fields["tools"]`
        # holds their request definitions.
        self._tools: list[BetaToolUnionParam | RunnableToolT] | None = None
        self.runnable_tools: dict[str, RunnableToolT] = {}
        self._fields = cast(ThreadFields, {})
        self._output_format: JSONOutputFormat[ResponseFormatT] | None = None

        self._stored: list[Entry] = []
        self._staged: list[Entry] = []
        self._cut_off_token: str | None = None
        self._cut_off_message_count = 0
        self._thread: ThreadPosition = New() if threading else "off"
        self._turn: Turn | None = None
        self._turn_number = 0
        self._updated_at_turn: dict[str, int] = {}
        """The `_turn_number` of the last update of each argument, so that a resume can drop older overrides."""
        self.unreleased_call_ids: set[str] = set()
        self._sent_with: TurnOverrides = {}
        """The overrides of the last request, with its `resumption`."""

        self.set_params(params)

    @property
    def threading(self) -> bool:
        """Whether turns send a `thread` field at all."""
        return self._thread not in ("off", "unthreaded")

    @property
    def previous_message_id(self) -> str | None:
        """The `id` of the stored reply the next turn continues from, or `None` when it starts a new thread."""
        return self._thread.previous_message_id if isinstance(self._thread, Continue) else None

    @property
    def messages(self) -> Sequence[BetaMessageParam]:
        """Every message the server holds plus those staged for the next turn, with any edits deferred by a turn in
        flight already applied."""
        if self._turn is not None and self._turn.replacement_history is not None:
            messages = list(self._turn.replacement_history)
        else:
            messages = [entry.param for entry in (*self._stored, *self._staged)]
        if self._turn is not None:
            messages.extend(map(_to_message_param, self._turn.deferred_messages))
        return tuple(messages)

    def append(self, messages: Iterable[BetaMessageParam | BetaMessage]) -> None:
        """Stage messages for the next turn, skipping the reply just recorded and deferring while a turn is in
        flight."""
        messages = [
            message if isinstance(message, BetaMessage) else replayable_message(message) for message in messages
        ]
        if self._turn is not None:
            self._turn.deferred_messages.extend(messages)
            return
        for message in messages:
            if self._repeats_last_reply(message):
                continue
            self._staged.append(Given(_to_message_param(message)))

    def _repeats_last_reply(self, message: BetaMessageParam | BetaMessage) -> bool:
        """Whether `message` is the reply last recorded, as returned, or a copy of it appended right after it."""
        reply = self._reply_to_continue
        if isinstance(message, BetaMessage):
            last_reply = self._last_reply
            if last_reply is not None and message.id == last_reply.id:
                return True
            if reply is None or not sends_token(reply.sent_with):
                return False
            message = _to_message_param(message)
        return reply is not None and same_message(message, reply.param)

    @property
    def _last_reply(self) -> BetaMessage | None:
        """The most recent reply the history records."""
        for entries in (self._staged, self._stored):
            for entry in reversed(entries):
                if isinstance(entry, Reply):
                    return entry.message
        return None

    def update(
        self, overrides: TurnOverrides, *, tools: Iterable[BetaToolUnionParam | RunnableToolT] | None = None
    ) -> None:
        """Apply the given request fields, tools and request options to all later turns. They stay, whatever the turn in
        flight was given for itself."""
        self._fields = override_fields(self._fields, overrides)
        self._updated_at_turn |= dict.fromkeys(overrides, self._turn_number)
        if tools is not None:
            self._updated_at_turn["tools"] = self._turn_number
            self._tools = tools if isinstance(tools, list) else list(tools)
            self._read_tools()
        self.options = override_request_options(self.options, overrides)
        if isinstance(self._thread, Created):
            for field in CREATE_ONLY_FIELDS:
                if field in overrides or (field == "tools" and tools is not None):
                    self._thread.given_for_the_turn.pop(field, None)

    def _read_tools(self) -> None:
        """Take the runnable tools and the request definitions from the tools. A list is kept as given and read again
        for each turn, like any other field, so the turn sees an edit of it in place."""
        if self._tools is not None:
            self.runnable_tools, self._fields["tools"] = _split_tools(self._tools)

    def fork(self) -> ThreadState[RunnableToolT, ResponseFormatT]:
        """A copy with the same history, request fields, tools and options that continues from no stored reply and
        has no turn in flight."""
        fork = copy.copy(self)
        fork.runnable_tools = dict(self.runnable_tools)
        fork._fields = copy.copy(self._fields)
        fork._updated_at_turn = dict(self._updated_at_turn)
        fork._stored = list(self._stored)
        fork._staged = list(self._staged)
        fork.unreleased_call_ids = set(self.unreleased_call_ids)
        fork._thread = New() if self.threading else self._thread
        fork._turn = None
        if self._turn is not None:
            if self._turn.replacement_history is not None:
                fork._stored = []
                fork._staged = [Given(message) for message in self._turn.replacement_history]
            fork.append(self._turn.deferred_messages)
        return fork

    def set_params(self, params: ParseMessageCreateParamsBase[ResponseFormatT]) -> None:
        """Replace the request fields, tools and output format with those of `params`, so that one it leaves out is no
        longer sent, except the container of the last reply, then `set_messages()`. The runnable tools stay registered
        until `params` give other tools."""
        params = cast(ParseMessageCreateParamsBase[ResponseFormatT], given(params))
        tools = cast("Iterable[BetaToolUnionParam | RunnableToolT] | None", params.get("tools"))
        old_fields, old_updates = self._fields, dict(self._updated_at_turn)
        self._fields = cast(ThreadFields, {k: v for k, v in params.items() if k in THREAD_FIELDS and k != "tools"})
        self._adopt_container(self._last_reply)
        self._tools = None
        if isinstance(self._thread, Created):
            self._thread.given_for_the_turn = TurnOverrides()
        self.update({}, tools=tools)
        changed = {f for f in THREAD_FIELDS if self._fields.get(f) != old_fields.get(f)}
        if container_id_of(params.get("container")) in (None, container_id_of(old_fields.get("container") or None)):
            changed.discard("container")
        self._updated_at_turn = old_updates | dict.fromkeys(changed, self._turn_number)
        output_type = cast("type[ResponseFormatT] | None", params.get("output_format"))
        self._output_format = JSONOutputFormat(output_type) if output_type is not None else None
        self.set_messages(params["messages"])

    def set_messages(self, messages: Iterable[BetaMessageParam]) -> None:
        """Take the history from `messages`: additions to the current history are staged, and any other list replaces it
        and starts a new thread."""
        messages = [replayable_message(message) for message in messages]
        if self._turn is not None:
            # A turn in flight has already sent what is staged: an edit that only appends to it is deferred like
            # `append()`, and a rewritten history replaces the thread (and anything deferred so far) once the turn ends.
            sent = [entry.param for entry in (*self._stored, *self._staged)]
            if same_messages(messages[: len(sent)], sent):
                self._turn.replacement_history = None
                self._turn.deferred_messages = list(messages[len(sent) :])
            else:
                self._turn.replacement_history = messages
                self._turn.deferred_messages = []
            return
        old_entries = [*self._stored, *self._staged]
        stored = [entry.param for entry in self._stored]
        if not same_messages(messages[: len(stored)], stored):
            self._stored = []
            if self.threading:
                self._thread = New()
        self._staged = []
        # A message that is a recorded reply keeps that record, so a history copied from `messages` or `params` and
        # edited still knows which of its messages the thread received rather than was given.
        replies = [entry for entry in old_entries if isinstance(entry, Reply)]
        for message in messages[len(self._stored) :]:
            if self._repeats_last_reply(message):
                continue
            recorded = next((entry for entry in reversed(replies) if same_message(message, entry.param)), None)
            self._staged.append(recorded or Given(message))

    @property
    def params(self) -> ThreadParams[RunnableToolT, ResponseFormatT]:
        """The thread as the arguments of one call for the whole conversation: its request fields, tools as given,
        output format, full history and `unsupported_request_behavior`. While the turn that creates the thread is in
        flight, what it was given for itself stands in for the thread's own. A new dict on each access."""
        params: ThreadParams[RunnableToolT, ResponseFormatT] = {
            **self._fields,
            "messages": list(self.messages),
            "unsupported_request_behavior": self.unsupported_request_behavior,
        }
        if self._tools is not None:
            params["tools"] = list(self._tools)
        if self._turn is not None and isinstance(self._thread, Created):
            params.update(cast("ThreadParams[RunnableToolT, ResponseFormatT]", self._thread.given_for_the_turn))
        if self._output_format is not None:
            params["output_format"] = self._output_format.output_type
        return params

    @property
    def output_format(self) -> ResponseFormatT | NotGiven:
        if self._output_format is None:
            return not_given
        # The parse helpers type the output class as `ResponseFormatT` itself rather than `type[ResponseFormatT]`.
        return cast(ResponseFormatT, self._output_format.output_type)

    @property
    def has_staged_messages(self) -> bool:
        return bool(self._staged)

    @property
    def is_thread(self) -> bool:
        """Whether the conversation started as a thread, even if it has stopped threading."""
        return self._thread != "off"

    def start_turn(self, messages: Iterable[BetaMessageParam | BetaMessage]) -> None:
        """Stage `messages` and start the turn that sends them. The turn goes out even if nothing is staged then."""
        if self._turn is not None:
            raise AnthropicError("Another `send()`, `parse()` or `stream()` is already in progress on this thread")
        staged_before = len(self._staged)
        self.append(messages)
        self._turn = Turn(self._staged[staged_before:], thread_token=sent_token(self._fields))
        self._turn_number += 1
        self._retry_partial_turn()

    def end_turn(self) -> None:
        """Mark the turn in flight finished, take back the messages it was started with unless a reply to them
        was kept, and apply the history edits deferred during it."""
        if self._turn is not None and self._turn.stored_before_stop is not None:
            self._take_back_stop()
            if not self._turn.started_with:
                self._keep_token_for_retry()
            if self.previous_message_id is not None:
                self._start_new_thread("resume_failed")
        turn, self._turn = self._turn, None
        if turn is None:
            raise RuntimeError("No `send()`, `parse()` or `stream()` is in progress on this thread")
        # A reply that was kept has moved everything staged into the stored history.
        self._staged = [entry for entry in self._staged if entry not in turn.started_with]
        if turn.replacement_history is not None:
            self.set_messages(turn.replacement_history)
        self.append(turn.deferred_messages)

    def recovers_from(self, error: APIStatusError, overrides: TurnOverrides) -> bool:
        """Whether the turn, which was sent with `overrides`, should be sent again because `error` is a thread rejection
        this state has now adjusted for. With `"continue_unthreaded"` a replay that finds the new thread lost as well
        stops threading, because the server may be unable to store the conversation. A turn whose request fields differ
        from the replay's is replayed instead, because the change may be why the server did not find the thread."""
        continue_unthreaded = self.unsupported_request_behavior == "continue_unthreaded"
        replay_reason = _replay_reason(error)
        if replay_reason is not None and isinstance(self._thread, Continue):
            lost_again = replay_reason == "thread_not_found" and self._thread.replay_fields is not None
            if (
                lost_again
                and continue_unthreaded
                and self._thread.replay_fields
                == _compared_fields(self._request_params(self._with_resumption(overrides)))
            ):
                log.info(
                    "The server lost the thread again right after a replay; continuing without a thread: "
                    "previous_message_id=%s",
                    self.previous_message_id,
                )
                self.stop_threading()
            else:
                self._start_new_thread(replay_reason)
            return True
        unsupported = _unsupported_features(error)
        if unsupported is not None and self.threading and continue_unthreaded:
            log.info(
                "The server cannot thread this request; continuing without a thread: unsupported=%s",
                ",".join(unsupported),
            )
            self.stop_threading()
            return True
        return False

    def _start_new_thread(self, reason: NewThreadReason) -> None:
        """Stop continuing from the stored reply so the turn re-sends the full history under a new thread."""
        log.info(
            "Replaying the full message history under a new thread: reason=%s previous_message_id=%s",
            reason,
            self.previous_message_id,
        )
        self._thread = New(replaces_lost_thread=reason == "thread_not_found")

    def stop_threading(self) -> None:
        """Drop the `thread` field from this turn and every later one."""
        if self.threading:
            self._thread = "unthreaded"

    def record_reply(self, message: BetaMessage) -> None:
        """Record `message` as the turn's reply, for the next turn to continue from. A refused turn is not recorded, and
        the next turn starts a new thread, because the server may hold the refused turn. The server stores no turn that
        a fallback model wrote, so the turn after one starts a new thread as well."""
        refused = message.stop_reason == "refusal" and self._thread != "off"
        if enables_resumption(self._fields):
            self._fields["resumption"] = {"type": "enabled"}
        self._take_back_stop()
        if refused:
            if self.previous_message_id is not None:
                self._start_new_thread("refusal")
            return
        self._store_turn(Reply(message, sent_with=self._sent_with, turn_number=self._turn_number))
        if isinstance(self._thread, Created):
            tools = self._thread.given_for_the_turn.get("tools")
            self.update(self._thread.given_for_the_turn, tools=None if tools == self._fields.get("tools") else tools)
        if isinstance(self._thread, (Created, Continue)):
            self._thread = Continue(
                previous_message_id=message.id,
                created_with=self._thread.created_with,
                replay_fields=self._thread.replay_fields if isinstance(self._thread, Created) else None,
            )
            if any(iteration.type == "fallback_message" for iteration in message.usage.iterations or ()):
                self._start_new_thread("fallback_message")
        self._adopt_container(message)

    def record_stop(self, message: BetaMessage) -> None:
        """Record `message`, the turn so far, as the reply to resume from. The next reply replaces it."""
        assert self._turn is not None
        self._take_back_stop()
        stored_before = len(self._stored)
        self.record_reply(message)
        self._turn.stored_before_stop = stored_before

    def _take_back_stop(self) -> None:
        """Undo `record_stop()`, and stage the messages of the turn again."""
        turn = self._turn
        if turn is None or turn.stored_before_stop is None:
            return
        self._staged = self._stored[turn.stored_before_stop : -1]
        del self._stored[turn.stored_before_stop :]
        turn.stored_before_stop = None

    def stream_started(self, message_id: str) -> None:
        assert self._turn is not None
        self._turn.last_stream_id = message_id

    def record_streamed_reply(self, snapshot: BetaMessage) -> None:
        """Record `snapshot` with the `id` of the last response. A resumed stream has the `id` of the first one."""
        assert self._turn is not None
        snapshot.id = self._turn.last_stream_id or snapshot.id
        self.record_reply(snapshot)

    def _adopt_container(self, reply: BetaMessage | None) -> None:
        """Continue in the container of `reply` on later turns, unless the thread already names one: container-bound
        server tools reject a follow-up request that omits the container the previous turn ran in."""
        if reply is None or reply.container is None:
            return
        container = self._fields.get("container")
        if container is None:
            self._fields["container"] = reply.container.id
        elif isinstance(container, dict) and not container.get("id"):
            self._fields["container"] = {**container, "id": reply.container.id}

    def record_partial_reply(self, snapshot: BetaMessage, completed_blocks: int) -> None:
        """Record a turn whose stream ended after `message_start` and before `message_stop`. The next turn starts a new
        thread because the server holds either the whole reply or none of it. `completed_blocks` is how many content
        blocks received `content_block_stop`."""
        if snapshot.stop_reason == "refusal" and self._thread != "off":
            self.record_reply(snapshot)
            return
        self._take_back_stop()
        self._keep_token_for_retry()
        partial_reply = _partial_reply(snapshot, completed_blocks)
        self._store_turn(
            Reply(partial_reply, sent_with=self._sent_with, turn_number=self._turn_number, partial=True)
            if partial_reply is not None
            else None
        )
        if self.previous_message_id is not None:
            self._start_new_thread("stream_ended_before_message_stop")

    def _keep_token_for_retry(self) -> None:
        assert self._turn is not None
        token = sent_token(self._turn.params)
        if token and token == self._turn.thread_token and self._updated_at_turn.get("resumption") != self._turn_number:
            self._fields["resumption"] = {"type": "enabled", "token": token}
        if token == sent_token(self._fields):
            self._cut_off_token = token
            self._cut_off_message_count = len(self._stored) + len(self._staged)

    def retry_resumable_turn(self, *, auto_resumes: bool) -> None:
        reply = self._reply_to_continue
        if reply is None:
            return
        if enables_resumption(reply.sent_with) or (auto_resumes and "resumption" not in reply.sent_with):
            self._retry_partial_turn()

    def _retry_partial_turn(self) -> None:
        """If nothing is staged and the history ends with a turn whose stream ended early (its messages, then its
        partial reply if any content arrived), drop the partial reply and stage those messages again so this turn
        re-sends them."""
        if self._staged or not self._stored:
            return
        tail = self._stored[-1]
        if isinstance(tail, Reply):
            if not tail.partial:
                return
            self._stored.pop()
        turn_start = _answered_count(self._stored)
        self._staged = self._stored[turn_start:]
        del self._stored[turn_start:]
        log.info(
            "Re-sending the turn whose reply ended before `message_stop`: partial_reply_id=%s",
            tail.message.id if isinstance(tail, Reply) else None,
        )

    def _store_turn(self, reply: Reply | None) -> None:
        """Move what was staged into the stored history, followed by `reply` if there is one."""
        self._stored.extend(self._staged)
        self._staged = []
        if reply is not None:
            self._stored.append(reply)

    def create_arguments(self, overrides: TurnOverrides, *, stream: bool) -> CreateArguments:
        """Settle the `thread` field for this turn and build its `create()` keyword arguments except `stream`:
        request fields, betas, the delta or full history, and request options."""
        assert self._turn is not None
        overrides = self._with_resumption(overrides)
        params = self._request_params(overrides)
        if self._turn.stored_before_stop is None:
            self._turn.params = params
        kept = {f: v for f, v in params.items() if f in overrides or f == "resumption"}
        self._sent_with = cast(TurnOverrides, {**overrides, **kept})
        thread = self._thread_for_turn(params, overrides)
        arguments: CreateArguments = {
            **params,
            # A `continue` sends only what the server lacks. With nothing staged after a `pause_turn` reply that is
            # nothing: the server holds the unfinished turn and resumes it from an empty `messages`.
            "messages": [
                *(() if self.previous_message_id is not None else self._stored_messages_to_send_again(params)),
                *(entry.param for entry in self._staged),
            ],
            **self._request_options(overrides, stream=stream),
        }
        if sends_token(params):
            arguments["messages"] = join_last_turn(arguments["messages"])
        betas = params.get("betas") or []
        if self.threading and MESSAGE_THREADS_BETA not in betas:
            arguments["betas"] = [*betas, MESSAGE_THREADS_BETA]
        if thread is not None:
            arguments["thread"] = thread
            if thread["type"] == "continue":
                for field in CREATE_ONLY_FIELDS:
                    arguments.pop(field, None)
        return arguments

    def _request_params(self, overrides: TurnOverrides) -> ThreadFields:
        assert self._turn is not None
        if self._turn.stored_before_stop is None:
            return self._turn_params(overrides)
        return override_fields(self._turn.params, overrides)

    def _with_resumption(self, overrides: TurnOverrides) -> TurnOverrides:
        """`overrides`, with what the request needs to resume the last reply if it stopped early, or without the
        thread's token once messages follow the turn it was sent with."""
        has_new_messages = len(self._stored) + len(self._staged) > self._cut_off_message_count
        if has_new_messages and self._cut_off_token and self._cut_off_token == sent_token(self._fields):
            overrides = {"resumption": {"type": "enabled"}, **overrides}

        reply = self._reply_to_continue
        fields = override_fields(self._fields, overrides)
        enabled = {"type": "enabled"}
        if reply is None or fields.get("compaction") or fields.get("resumption", enabled) != enabled:
            return overrides

        is_enabled = reply.message.stop_details is not None or enables_resumption(fields)
        updated = {f for f, turn_number in self._updated_at_turn.items() if turn_number >= reply.turn_number}
        ran_in = reply.message.container
        if ran_in is not None and self._fields.get("container") in (ran_in.id, {"id": ran_in.id}):
            updated.discard("container")
        stale = () if reply.turn_number == self._turn_number else {*updated, "fallback_credit_token"}
        kept = {f: v for f, v in reply.sent_with.items() if f not in stale}
        resume = cast(TurnOverrides, {**kept, **overrides})
        if self.next_token is not None:
            resume["resumption"] = {"type": "enabled", "token": self.next_token}
        elif reply.message.stop_reason == "pause_turn" and is_enabled:
            resume["resumption"] = {"type": "disabled"}
        else:
            return overrides

        if reply.message.container is not None:
            container = override_fields(self._fields, resume).get("container") or None
            named_after_stop = container_id_of(container) and ("container" in overrides or "container" in stale)
            if not named_after_stop:
                resume["container"] = with_container_id(container, reply.message.container.id)
        return resume

    @property
    def _reply_to_continue(self) -> Reply | None:
        entries = self._staged or self._stored
        return entries[-1] if entries and isinstance(entries[-1], Reply) else None

    @property
    def next_token(self) -> str | None:
        """The token that resumes the last reply, if it has one."""
        reply = self._reply_to_continue
        return None if reply is None else resumption_token(reply.message)

    @property
    def next_turn_resumes(self) -> bool:
        next_turn = self.fork()
        next_turn._retry_partial_turn()
        reply = next_turn._reply_to_continue
        is_paused = reply is not None and reply.message.stop_reason == "pause_turn"
        return is_paused or sends_token({**self._fields, **next_turn._with_resumption({})})

    def blocks_resumed_by(self, message: BetaMessage) -> list[BetaContentBlock]:
        """The earlier blocks of the turn that the reply `message` resumed."""
        entries = [*self._stored, *self._staged]
        for index, entry in enumerate(entries):
            if isinstance(entry, Reply) and entry.message.id == message.id and sends_token(entry.sent_with):
                return _unfinished_turn(entries[:index])
        return []

    @property
    def blocks_being_resumed(self) -> list[BetaContentBlock]:
        """The earlier blocks of the turn that the current request resumes."""
        return _unfinished_turn([*self._stored, *self._staged]) if sends_token(self._sent_with) else []

    @property
    def ends_in_thinking_or_server_tool(self) -> bool:
        blocks = _unfinished_turn([*self._stored, *self._staged])
        return bool(blocks) and blocks[-1].type.endswith(("thinking", "_tool_use", "_tool_result"))

    def _stored_messages_to_send_again(self, params: ThreadFields) -> list[BetaMessageParam]:
        """The stored history as a turn that sends the whole history sends it: the messages up to the last reply go
        without the `cache_control` of their blocks, because each was set for the turn that sent it first, and a request
        takes only a few of them. A turn that is resumed from its token keeps its own."""
        messages = [entry.param for entry in self._stored]
        if self._thread == "off":
            return messages
        earlier = list(self._stored)
        if sends_token(params) and not self._staged:
            while earlier and isinstance(earlier[-1], Reply):
                earlier.pop()
        count = _answered_count(earlier)
        answered = cast("list[BetaMessageParam]", without_cache_control(as_sent(messages[:count])))
        return [*answered, *messages[count:]]

    def check_next_turn(self, overrides: TurnOverrides) -> None:
        """Raise what the next turn with `overrides` would raise before it is sent."""
        if isinstance(self._thread, Continue):
            self._thread.check_create_only_fields(self._turn_params(overrides))

    def _thread_for_turn(self, params: ThreadFields, overrides: TurnOverrides) -> BetaMessageThreadParam | None:
        """The `thread` field of a turn that sends `params`, the thread's fields with `overrides`. The server takes the
        create-only fields from the thread on a `continue`, so a turn that changes one is refused, and a `create`
        records the ones it sends."""
        if self._thread == "off" or self._thread == "unthreaded":
            return None
        if isinstance(self._thread, Continue):
            self._thread.check_create_only_fields(params)
            return {"type": "continue", "previous_message_id": self._thread.previous_message_id}
        created_with = {f: params.get(f) for f in CREATE_ONLY_FIELDS if f in params}
        self._thread = Created(
            # A copy, so that an edit of them in place differs from it on the next turn.
            created_with=cast(TurnOverrides, as_sent(created_with)),
            given_for_the_turn=cast(TurnOverrides, {f: v for f, v in created_with.items() if f in overrides}),
            replay_fields=_compared_fields(params) if self._thread.replaces_lost_thread else None,
        )
        return {"type": "create"}

    def _turn_params(self, overrides: TurnOverrides) -> ThreadFields:
        """The thread's request fields with this turn's overrides, and the output format as `output_config`."""
        self._read_tools()
        params = override_fields(self._fields, overrides)
        if "tools" in overrides:
            # Read once: a `create` sends them and records them for the thread.
            params["tools"] = list(overrides["tools"])
        if self._output_format is not None:
            params["output_config"] = merge_output_config(
                params.get("output_config") or omit, self._output_format.format_param
            )
        return params

    def _request_options(self, overrides: TurnOverrides, *, stream: bool) -> RequestOptions:
        assert self._turn is not None
        options = override_request_options(self.options, overrides)
        headers = options.get("extra_headers", {})
        if "_helper_headers" in overrides:
            headers = self._turn.runner_headers or merge_headers(overrides["_helper_headers"], headers)
            self._turn.runner_headers = headers
        if stream:
            headers = merge_headers(
                {STAINLESS_HELPER_METHOD_HEADER: HELPER_METHOD_STREAM, STAINLESS_STREAM_HELPER_HEADER: "beta.messages"},
                headers,
            )
        if self.threading:
            headers = _with_threads_beta(headers)
        options["extra_headers"] = merge_headers(headers, self._helper_headers)
        return options


class New:
    """The next turn is a `create` with the whole history. `replaces_lost_thread` says whether the server did not find
    the thread before it."""

    __slots__ = ("replaces_lost_thread",)

    def __init__(self, *, replaces_lost_thread: bool = False) -> None:
        self.replaces_lost_thread = replaces_lost_thread


class Created:
    """A `create` went out with the create-only fields `created_with`, of which `given_for_the_turn` are not the
    thread's own. The next turn is a `create` as well, unless the reply arrives first. `replay_fields` are all the
    request fields it went out with if the server did not find the thread before it, and `None` otherwise."""

    __slots__ = ("created_with", "given_for_the_turn", "replay_fields")

    def __init__(
        self, *, created_with: TurnOverrides, given_for_the_turn: TurnOverrides, replay_fields: ThreadFields | None
    ) -> None:
        self.created_with = created_with
        self.given_for_the_turn = given_for_the_turn
        self.replay_fields = replay_fields

    @property
    def replaces_lost_thread(self) -> bool:
        return self.replay_fields is not None


class Continue:
    """The server holds the thread up to the reply `previous_message_id`, so the next turn is a `continue` with only
    what is staged. If that is the first `continue` of a thread that replaced one the server did not find,
    `replay_fields` are the request fields the thread was created with, and `None` otherwise."""

    __slots__ = ("previous_message_id", "created_with", "replay_fields")

    def __init__(
        self, *, previous_message_id: str, created_with: TurnOverrides, replay_fields: ThreadFields | None
    ) -> None:
        self.previous_message_id = previous_message_id
        self.created_with = created_with
        self.replay_fields = replay_fields

    def check_create_only_fields(self, params: ThreadFields) -> None:
        changed = [
            f"`{field}`" for field in CREATE_ONLY_FIELDS if as_sent(params.get(field)) != self.created_with.get(field)
        ]
        if changed:
            message = (
                f"Cannot change {' and '.join(changed)} on a thread: the server keeps the ones the thread was "
                "created with. To change them, start a new thread from `thread.params`."
            )
            if "`tools`" in changed:
                message += (
                    " To add or remove tools on this thread, send `tool_addition` or `tool_removal` blocks in a "
                    "`system` message."
                )
            raise AnthropicError(message)


ThreadPosition = Literal["off", "unthreaded"] | New | Created | Continue
"""Where the next turn stands on a server-side thread. `"off"` turns carry no `thread` field because the conversation
was never a thread, and `"unthreaded"` ones because the thread stopped threading. Both send the whole history."""


class Given:
    """A message of the history that the caller gave."""

    __slots__ = ("param",)

    def __init__(self, param: BetaMessageParam) -> None:
        self.param = param


class Reply:
    """A message of the history that the thread received from the server. It is `partial` if its stream ended before
    `message_stop`, and `sent_with` has the overrides of its request."""

    __slots__ = ("param", "message", "partial", "sent_with", "turn_number")

    def __init__(
        self, message: BetaMessage, *, sent_with: TurnOverrides, turn_number: int, partial: bool = False
    ) -> None:
        self.param = _to_message_param(message)
        self.message = message
        self.partial = partial
        self.sent_with = sent_with
        self.turn_number = turn_number


Entry = Given | Reply


class Turn:
    """A turn in flight: the entries staged by the call that started it, and the history edits to apply once it
    ends."""

    params: ThreadFields

    def __init__(self, started_with: list[Entry], *, thread_token: str | None) -> None:
        self.started_with = started_with
        self.thread_token = thread_token
        self.deferred_messages: list[BetaMessageParam | BetaMessage] = []
        self.replacement_history: list[BetaMessageParam] | None = None
        self.stored_before_stop: int | None = None
        """The length of the stored history before `record_stop()`, while the turn is being resumed."""
        self.last_stream_id: str | None = None
        self.runner_headers: dict[str, str] | None = None


class JSONOutputFormat(Generic[ResponseFormatT]):
    """An `output_format` class and the `output_config.format` param generated from its JSON schema."""

    def __init__(self, output_type: type[ResponseFormatT]) -> None:
        self.output_type = output_type
        self.format_param = to_json_output_format(output_type)


MESSAGE_THREADS_BETA = "message-threads-2026-08-12"

# Request fields the server takes from the thread on a `continue` and rejects if the request repeats them.
CREATE_ONLY_FIELDS: Sequence[Literal["system", "tools"]] = ("system", "tools")


def _with_threads_beta(headers: Mapping[str, str | Omit]) -> dict[str, str]:
    """`headers` with the threads beta appended to a caller-set `anthropic-beta` header, which would otherwise replace
    the one `create()` builds from `betas`."""
    caller_betas = build_headers(headers)[0].get("anthropic-beta")
    if caller_betas is None:
        return merge_headers(headers)
    return merge_headers(headers, {"anthropic-beta": _append_header_value(caller_betas, MESSAGE_THREADS_BETA)})


def _compared_fields(params: ThreadFields) -> ThreadFields:
    return cast(ThreadFields, as_sent({f: v for f, v in params.items() if f != "resumption"}))


def _replay_reason(error: APIStatusError) -> ReplayErrorCode | None:
    """The `error_code` of a rejection that a full replay under a new thread recovers from, if it is one."""
    error_code = _error_details(error).get("error_code")
    return next((code for code in _REPLAY_ERROR_CODES if code == error_code), None)


ReplayErrorCode = Literal["thread_not_found", "thread_already_continued", "thread_continue_in_flight"]

_REPLAY_ERROR_CODES: tuple[ReplayErrorCode, ...] = get_args(ReplayErrorCode)

NewThreadReason = (
    ReplayErrorCode | Literal["stream_ended_before_message_stop", "refusal", "fallback_message", "resume_failed"]
)


def _unsupported_features(error: APIStatusError) -> list[str] | None:
    """The `unsupported` values of a `thread_unsupported_request` rejection, none if it lists none, or `None` for any
    other error."""
    details = _error_details(error)
    if details.get("error_code") != "thread_unsupported_request":
        return None
    unsupported = details.get("unsupported")
    return [str(feature) for feature in unsupported] if is_list(unsupported) else []


def _error_details(error: APIStatusError) -> dict[object, object]:
    """The `error.details` object of the response body, or an empty one when the body has none."""
    body = error.body
    error_body = body.get("error") if is_dict(body) else None
    details = error_body.get("details") if is_dict(error_body) else None
    return details if is_dict(details) else {}


def _partial_reply(snapshot: BetaMessage, completed_blocks: int) -> BetaMessage | None:
    """The part of a streamed reply worth keeping when the stream ended early, or `None` if nothing is. An unfinished
    block stays only if it is `text`, because the `input` or `signature` of any other is incomplete."""
    content = list(snapshot.content[:completed_blocks])
    unfinished = snapshot.content[completed_blocks] if completed_blocks < len(snapshot.content) else None
    if unfinished is not None and unfinished.type == "text" and unfinished.text:
        content.append(unfinished)
    if not content:
        return None
    partial_reply = model_copy(snapshot)
    partial_reply.content = content
    return partial_reply


def _answered_count(entries: list[Entry]) -> int:
    """How many messages there are up to the last reply. Those after it were sent and never answered."""
    return max((i + 1 for i, entry in enumerate(entries) if isinstance(entry, Reply)), default=0)


def _unfinished_turn(entries: list[Entry]) -> list[BetaContentBlock]:
    last = join_last_turn([entry.param for entry in entries])[-1]
    content: object = last["content"] if last["role"] == "assistant" else []
    return construct_type_unchecked(type_=list[BetaContentBlock], value=as_sent(content))


def same_messages(a: Sequence[BetaMessageParam], b: Sequence[BetaMessageParam]) -> bool:
    return len(a) == len(b) and all(map(same_message, a, b))


def same_message(a: BetaMessageParam, b: BetaMessageParam) -> bool:
    """Whether `a` and `b` are sent as the same message. A recorded reply holds its content blocks as models, and the
    caller gives the same blocks back as dicts or as the blocks of the parsed reply, which compare unequal to them."""
    return a is b or (a["role"] == b["role"] and as_sent(a) == as_sent(b))


def as_sent(value: object) -> object:
    """A copy of `value` with every model in it dumped as a request body sends it."""
    if isinstance(value, pydantic.BaseModel):
        return openapi_model_dump(value)
    if isinstance(value, Mapping):
        return {key: as_sent(item) for key, item in cast("Mapping[object, object]", value).items()}
    if isinstance(value, Collection) and not isinstance(value, (str, bytes, bytearray)):
        return [as_sent(item) for item in cast("Collection[object]", value)]
    return value


def without_cache_control(value: object) -> object:
    """A copy of `value`, which `as_sent()` returned, without the `cache_control` of any block in it, however deep. Only
    the keys that hold blocks are followed, so free-form data such as a tool's `input` stays as it is."""
    if is_dict(value):
        return {
            key: without_cache_control(item) if key in KEYS_THAT_HOLD_BLOCKS else item
            for key, item in value.items()
            if key != "cache_control"
        }
    if is_list(value):
        return [without_cache_control(item) for item in value]
    return value


KEYS_THAT_HOLD_BLOCKS = ("content", "source", "tool", "definition", "tool_references")


def _split_tools(
    tools: Iterable[BetaToolUnionParam | RunnableToolT],
) -> tuple[dict[str, RunnableToolT], list[BetaToolUnionParam]]:
    runnable_tools: list[RunnableToolT] = []
    definitions: list[BetaToolUnionParam] = []
    for tool in tools:
        if isinstance(tool, RUNNABLE_TOOL_TYPES):
            runnable_tools.append(tool)
            definitions.append(tool.to_dict())
        else:
            definitions.append(tool)
    return tool_registry(runnable_tools), definitions


RUNNABLE_TOOL_TYPES = (BetaFunctionTool, BetaBuiltinFunctionTool, BetaAsyncFunctionTool, BetaAsyncBuiltinFunctionTool)


def replayable_message(message: BetaMessageParam) -> BetaMessageParam:
    """Keep iterator-backed content in the history, at any depth, so each request can send the same blocks."""
    return cast("BetaMessageParam", materialize_iterators(message))


def materialize_iterators(value: object) -> object:
    """Read each iterator into a list, copying only the containers on the way to one so other values keep their
    identity."""
    if isinstance(value, Iterator):
        iterator = cast("Iterator[object]", value)
        return [materialize_iterators(item) for item in iterator] if is_sent_as_list(iterator) else iterator

    if isinstance(value, Mapping):
        mapping = cast("Mapping[str, object]", value)
        materialized = {key: materialize_iterators(item) for key, item in mapping.items()}
        changed = any(materialized[key] is not item for key, item in mapping.items())
        return materialized if changed else mapping

    if isinstance(value, (list, tuple)):
        items = cast("Sequence[object]", value)
        materialized_items = [materialize_iterators(item) for item in items]
        changed = any(new is not old for new, old in zip(materialized_items, items, strict=True))
        return materialized_items if changed else items

    return value


def _to_message_param(message: BetaMessageParam | BetaMessage) -> BetaMessageParam:
    if isinstance(message, BetaMessage):
        return {"role": message.role, "content": message.content}
    return message
