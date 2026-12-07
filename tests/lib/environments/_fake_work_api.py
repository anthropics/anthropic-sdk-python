from __future__ import annotations

import io
import json
import math
import base64
import asyncio
import zipfile
from typing import Any, cast
from pathlib import Path
from datetime import datetime, timezone, timedelta
from collections import deque
from dataclasses import field, replace, dataclass
from collections.abc import Mapping, Callable, Sequence, AsyncIterator
from typing_extensions import override

import anyio
import httpx2

from anthropic import APIStatusError
from anthropic.types.beta.environments import BetaSelfHostedWork

from ..tools._fake_sessions_api import (
    MIN_LATENCY,
    Step,
    Disabled,
    Connection,
    FakeSession,
    VirtualClockLoop,
    error,
    require,
)
from ..tools.memory_sync._fake_anthropic import fake_anthropic

ENVIRONMENT, ENVIRONMENT_KEY, SESSION = "env_1", "env_key", "sesn_1"
"""A work item has the ID of its session. Only `SESSION` exists in the Sessions API."""

TOKEN_LIFE = 3600.0
REDELIVERY_SECONDS = 5.0
MAX_DELIVERIES = 3
INPUT_INTERVAL = 60.0
UNCLAIMED_LIMIT = 600.0
JSON = {"content-type": "application/json"}
EPOCH = datetime(2026, 1, 1, tzinfo=timezone.utc)

Fault = int | str | None
"""A status, `reset` (a connection error), `hang` (no response until the request times out), `endless` (a response that
never completes or times out), `html` or `half_json` (a 200 that is not from the API), `html_413` (a 413 that is not
from the API), `bug` (an exception that no API failure raises), or `None` to let the request through."""


@dataclass(frozen=True)
class Variant:
    """Responses that the API reference does not specify, so that a client has to handle each."""

    ttl: int = 300

    empty_poll_seconds: float = 0.1

    issues_tokens: bool = True

    accepts_earlier_heartbeat: bool = False
    """A heartbeat may expect the time of any heartbeat since the ack."""

    rejects_earlier_tokens: bool = False
    """The token of an earlier delivery gets 412 for a heartbeat, and its stop does nothing."""

    poll_claims: bool = False
    """A poll starts the lease, and the heartbeats of its token are not compared. Needs `rejects_earlier_tokens`."""

    stops_before_token_expiry: bool = False
    """An item whose token is about to expire becomes `stopping`."""

    requeues_unfinished: bool = False
    """An item that becomes `stopped` while its session is running or waits for a result is queued again, up to a limit."""


@dataclass
class Item:
    id: str

    data: object

    state: str = "queued"

    delivery: int = 0

    in_queue: bool = True

    polls: list[float] = field(default_factory=list[float])

    acked_at: float | None = None

    claimed_by_poll: bool = False

    last_heartbeat: float | None = None

    holder: str | None = None
    """The client whose claim, ack or heartbeat took effect last in this delivery. No response shows it."""

    @property
    def lease_start(self) -> float | None:
        return self.acked_at if self.last_heartbeat is None and self.claimed_by_poll else self.last_heartbeat


@dataclass(frozen=True)
class Token:
    delivery: int
    expires_at: float


@dataclass
class Request:
    at: float

    client: str

    kind: str

    http: httpx2.Request

    status: int | str = "pending"

    responded_at: float = math.inf

    body: Any = None
    """Set whether or not the client got the response."""

    delivery: int | None = None

    stream: Connection | None = None

    @property
    def credential(self) -> str:
        return self.http.headers.get("authorization", "").removeprefix("Bearer ")

    @property
    def expected(self) -> str | None:
        return self.http.url.params.get("expected_last_heartbeat")


@dataclass
class Trace:
    """Times are seconds since the clients started."""

    api: FakeApi

    steps: list[Step] = field(default_factory=list[Step])

    requests: list[Request] = field(default_factory=list[Request])

    starts: list[tuple[float, str, str]] = field(default_factory=list[tuple[float, str, str]])

    items: list[BetaSelfHostedWork] = field(default_factory=list[BetaSelfHostedWork])

    blocked: list[tuple[float, float]] = field(default_factory=list[tuple[float, float]])

    cancelled_at: dict[str, float] = field(default_factory=dict[str, float])

    exited: dict[str, float] = field(default_factory=dict[str, float])

    errors: dict[str, Exception] = field(default_factory=dict[str, Exception])

    @property
    def started(self) -> list[tuple[str, str]]:
        return [(worker, id) for _, worker, id in self.starts]

    @property
    def yielded(self) -> list[str]:
        return [item.id for item in self.items]

    def of(self, *kinds: str, client: str | None = None) -> list[Request]:
        return [r for r in self.requests if (not kinds or r.kind in kinds) and client in (None, r.client)]

    def kinds(self) -> list[str]:
        return [request.kind for request in self.requests]

    def times(self, kind: str) -> list[float]:
        return [request.at for request in self.of(kind)]

    def statuses(self, kind: str) -> list[int | str]:
        return [request.status for request in self.of(kind)]


class BrokenBody(httpx2.AsyncByteStream):
    @override
    async def __aiter__(self) -> AsyncIterator[bytes]:
        yield b"{"
        raise httpx2.ReadError("connection reset")


class SharedSession(FakeSession):
    skills: Sequence[str] = ()
    multiagent: object = None
    resources: Sequence[Mapping[str, object]] = ()

    @override
    def _respond(self, kind: str, request: httpx2.Request) -> httpx2.Response:
        if self.state == "deleted" or kind not in ("stream", "get"):
            return super()._respond(kind, request)
        if kind == "get":
            agent = {**agent_with_skills(*self.skills), "multiagent": self.multiagent}
            session = {"id": SESSION, "status": self.status(), "agent": agent, "resources": self.resources}
            return httpx2.Response(200, json=session)
        self._newest = Connection(self)
        self.streams.append(self._newest)
        return httpx2.Response(200, stream=self._newest, headers={"content-type": "text/event-stream"})

    def waits_for_result(self) -> bool:
        return self.state == "live" and any(thread.status == "requires_action" for thread in self.threads.values())


class FakeApi:
    def __init__(self, *, variant: Variant, latency: float, items: Sequence[str]) -> None:
        self.variant, self.latency = variant, latency
        self.session = SharedSession(
            latency=latency, page_size=1000, custom_permissions=False, lists_pending=True, self_hosted=False
        )
        self.now = self.session.now
        self.trace = Trace(self)
        self.items = {id: Item(id, data={"type": "session", "id": id}) for id in items}
        self.tokens: dict[str, Token] = {}
        self.secret: Callable[[str], object] = secret_of
        self.bugs: list[Exception] = []

        memory_client, self.memory = fake_anthropic({})
        self._memories = memory_client.beta.memory_stores.memories
        self._faults: dict[tuple[str, str], deque[tuple[Fault, bool]]] = {}
        self._disconnected_until: dict[str, float] = {}
        self._input_at = -math.inf

    @property
    def item(self) -> Item:
        return self.items[SESSION]

    def message(self) -> None:
        require(self.session.state == "live")
        try:
            self.session.start_turn()
        except Disabled:
            self.session.send_message()
        self.user_input()

    def user_input(self) -> None:
        """One soon after another does nothing."""
        now, item = self.now(), self.item
        if now - self._input_at < INPUT_INTERVAL:
            return
        self._input_at = now

        if item.state == "stopped":
            self._requeue(item)

    def stop_from_outside(self, force: bool = False) -> None:
        self._handle_stop(self.item, force, token=None)

    def other_worker_claims(self) -> None:
        require(self._handle_ack(self.item, "other").status_code == 200)
        self._handle_heartbeat(self.item, "other", "NO_HEARTBEAT", token=None)

    def dispatch(self) -> None:
        """The token of the item is `token_0`."""
        self._handle_poll("dispatcher")
        self._handle_ack(self.item, "dispatcher")

    def enqueue(self, id: str, data: object = None) -> None:
        self.items[id] = Item(id, data=data or {"type": "session", "id": id})

    def attach_skills(self, *ids: str) -> None:
        self.session.skills = ids

    def set_multiagent(self, multiagent: object) -> None:
        self.session.multiagent = multiagent

    def attach_memory(self, files: Mapping[str, str], mount_path: Path, access: str = "read_write") -> None:
        store = {"memory_store_id": "memstore_notes", "mount_path": str(mount_path), "access": access}
        self.session.resources = [{"type": "memory_store", **store}]
        self.memory.files.update(files)
        self.memory_folder = mount_path

    def write_memory_file(self, name: str, text: str) -> None:
        (self.memory_folder / name).write_text(text)

    def remove_memory_file(self, name: str) -> None:
        (self.memory_folder / name).unlink()

    def expire_lease(self) -> None:
        item = self.item
        if item.lease_start is None:
            require(item.state == "starting" and self.now() - cast(float, item.acked_at) >= UNCLAIMED_LIMIT)
        else:
            require(item.state != "stopped" and self.now() - item.lease_start >= self.variant.ttl)
        self._stop(item)

    def set_ttl(self, seconds: int) -> None:
        self.variant = replace(self.variant, ttl=seconds)

    def expire_tokens(self, in_seconds: float = 0) -> None:
        expires_at = self.now() + in_seconds
        self.tokens = {name: Token(t.delivery, min(t.expires_at, expires_at)) for name, t in self.tokens.items()}

    def set_secret(self, secret: object) -> None:
        self.secret = lambda _token: secret

    def fail(self, client: str, kind: str, fault: Fault, times: int = 1, applied: bool = False) -> None:
        """With `applied`, the API handles the requests first."""
        self._faults.setdefault((client, kind), deque()).extend([(fault, applied)] * times)

    def disconnect(self, client: str, seconds: float) -> None:
        self._disconnected_until[client] = max(self._disconnected_until.get(client, 0), self.now() + seconds)
        for request in self.trace.of("stream", client=client):
            if request.stream is not None:
                request.stream.push("reset")

    def clear_faults(self) -> None:
        self._faults, self._disconnected_until = {}, {}

    def block_event_loop(self, seconds: float) -> None:
        """It breaks the requests in flight and delays the steps that follow."""
        self.trace.blocked.append((self.now(), self.now() + seconds))
        VirtualClockLoop.advance(cast(VirtualClockLoop, asyncio.get_running_loop()), seconds)

    async def handle(self, client: str, http: httpx2.Request) -> httpx2.Response:
        request = Request(self.now(), client, kind_of(http), http)
        self.trace.requests.append(request)
        faults = self._faults.get((client, request.kind))
        if self.now() < self._disconnected_until.get(client, 0):
            fault, applied = "reset", False
        else:
            fault, applied = faults.popleft() if faults else (None, False)

        request.status = "cancelled"
        try:
            response = await self._respond(request) if fault is None or applied else None
            if response is None:
                await anyio.sleep(self.latency + MIN_LATENCY)
            if request.stream is None and any(request.at <= start for start, _ in self.trace.blocked):
                fault = "reset"
            request.status = fault or cast(httpx2.Response, response).status_code
            if fault in ("hang", "endless"):
                await anyio.sleep(http.extensions["timeout"]["read"] if fault == "hang" else math.inf)
        except Exception as e:
            # The client would report it as a connection error.
            self.bugs.append(e)
            raise
        finally:
            request.responded_at = self.now()

        if fault == "hang":
            raise httpx2.ReadTimeout("timed out")
        if fault == "reset":
            raise httpx2.ReadError("connection reset")
        if fault == "cut_off":
            return httpx2.Response(200, stream=BrokenBody(), headers=JSON)
        if fault == "html":
            return httpx2.Response(200, html="<html>")
        if fault == "html_413":
            return httpx2.Response(413, html="<html>")
        if fault == "half_json":
            return httpx2.Response(200, content=b'{"id": ', headers=JSON)
        if fault == "bug":
            raise ZeroDivisionError
        return cast(httpx2.Response, response) if fault is None else error(int(fault), "injected")

    async def _respond(self, request: Request) -> httpx2.Response:
        token = self.tokens.get(request.credential)
        valid = request.credential == ENVIRONMENT_KEY if token is None else self.now() < token.expires_at
        if valid and request.kind in ("get", "list", "send", "stream"):
            response = await self.session.handle(request.http)
            if isinstance(response.stream, Connection):
                request.stream = response.stream
            return response

        await anyio.sleep(self.latency / 2)
        if not valid:
            response = refusal(401)
        elif request.kind.startswith("memory"):
            response = refusal(403) if token is None else await self._handle_memory(request.http)
        elif request.kind.startswith("skill"):
            response = skill_response(request)
        else:
            response = self._handle_work(request, token)
            request.body = response.json()
        blocks = request.kind == "poll" and request.body is None and "block_ms" in request.http.url.params
        await anyio.sleep(self.latency / 2 + MIN_LATENCY + self.variant.empty_poll_seconds * blocks)
        return response

    def _handle_work(self, request: Request, token: Token | None) -> httpx2.Response:
        _, _, _, environment, _, id, *_ = request.http.url.path.split("/")
        if request.kind == "poll":
            return refusal(401) if token else self._handle_poll(request.client)
        if environment != ENVIRONMENT or id not in self.items:
            return refusal(404)
        item = self.items[id]
        request.delivery = item.delivery
        if request.kind == "ack":
            return self._handle_ack(item, request.client)
        if request.kind == "heartbeat":
            return self._handle_heartbeat(item, request.client, request.expected, token)
        self._handle_stop(item, json.loads(request.http.content).get("force", False), token)
        return httpx2.Response(200, json=work_json(item))

    def _handle_poll(self, client: str) -> httpx2.Response:
        for item in self.items.values():
            if not item.in_queue or (item.polls and self.now() - item.polls[-1] < REDELIVERY_SECONDS):
                continue
            if len(item.polls) == MAX_DELIVERIES:
                item.in_queue = False
                continue
            if self.variant.poll_claims and item.state != "queued":
                continue
            item.polls.append(self.now())
            if self.variant.poll_claims:
                item.state, item.in_queue, item.claimed_by_poll = "active", False, True
                item.acked_at, item.holder = self.now(), client
            return httpx2.Response(200, json={**work_json(item), "secret": self._issue_secret(item)})
        return httpx2.Response(200, content="null", headers=JSON)

    def _issue_secret(self, item: Item) -> object:
        token = f"token_{len(self.tokens)}"
        self.tokens[token] = Token(item.delivery, self.now() + TOKEN_LIFE)
        return self.secret(token) if self.variant.issues_tokens else None

    def _handle_ack(self, item: Item, client: str) -> httpx2.Response:
        if item.claimed_by_poll and item.state == "active" and item.last_heartbeat is None:
            return httpx2.Response(200, json=work_json(item))
        if item.state != "queued" or not item.in_queue:
            return refusal(409)
        item.in_queue = False
        item.state, item.acked_at, item.holder = "starting", self.now(), client
        return httpx2.Response(200, json=work_json(item))

    def _handle_heartbeat(self, item: Item, client: str, expected: str | None, token: Token | None) -> httpx2.Response:
        if item.state not in ("stopping", "stopped"):
            if not self._accepts_heartbeat(item, expected, token):
                current = self._lease_json(item, extended=False)
                details = {"error_code": "heartbeat_precondition_failed", "current_state": current}
                return refusal(412, details)
            if item.state == "queued":
                item.acked_at = self.now()
            item.state, item.holder = "active", client
            if self.variant.stops_before_token_expiry and token is not None and token.expires_at - self.now() < 300:
                item.state = "stopping"
            else:
                item.last_heartbeat = self.now()
        lease = self._lease_json(item, extended=item.state == "active")
        return httpx2.Response(
            200, json={**lease, "type": "work_heartbeat", "last_heartbeat": lease["last_heartbeat"] or ""}
        )

    def _accepts_heartbeat(self, item: Item, expected: str | None, token: Token | None) -> bool:
        if self._is_rejected_as_earlier(item, token):
            return False
        if expected is None or (item.claimed_by_poll and token is not None):
            return True
        if expected == "NO_HEARTBEAT":
            return item.last_heartbeat is None
        if expected == timestamp(item.lease_start):
            return True
        since, latest = timestamp(item.acked_at), timestamp(item.lease_start)
        if not self.variant.accepts_earlier_heartbeat or since is None or latest is None:
            return False
        return parse_time(since) <= parse_time(expected) < parse_time(latest)

    def _handle_stop(self, item: Item, force: bool, token: Token | None) -> None:
        if item.state == "stopped" or self._is_rejected_as_earlier(item, token):
            return
        if force:
            self._stop(item)
        else:
            item.state = "stopping"

    def _is_rejected_as_earlier(self, item: Item, token: Token | None) -> bool:
        return self.variant.rejects_earlier_tokens and token is not None and token.delivery < item.delivery

    def _stop(self, item: Item) -> None:
        item.state = "stopped"
        unfinished = self.session.waits_for_result() or self.session.status() == "running"
        if self.variant.requeues_unfinished and unfinished and item.delivery < 9:
            self._requeue(item)

    def _requeue(self, item: Item) -> None:
        self.items[item.id] = Item(item.id, data=item.data, delivery=item.delivery + 1)

    def _lease_json(self, item: Item, *, extended: bool) -> dict[str, object]:
        return {
            "lease_extended": extended,
            "state": item.state,
            "last_heartbeat": timestamp(item.last_heartbeat),
            "ttl_seconds": self.variant.ttl,
        }

    async def _handle_memory(self, http: httpx2.Request) -> httpx2.Response:
        _, _, _, store, _, *id = http.url.path.split("/", 5)
        params = {key: value for key, value in http.url.params.items() if key not in ("beta", "limit")}
        body = json.loads(http.content or b"{}")
        try:
            if not id and http.method == "GET":
                memories: list[object] = [vars(memory) async for memory in self._memories.list(store, **params)]
                return httpx2.Response(200, json={"data": memories, "next_page": None})
            if not id:
                return httpx2.Response(200, json=vars(await self._memories.create(store, **body)))
            method = {"GET": "retrieve", "POST": "update", "DELETE": "delete"}[http.method]
            memory = await getattr(self._memories, method)(*id, memory_store_id=store, **params, **body)
            return httpx2.Response(200, json=vars(memory))
        except APIStatusError as e:
            return refusal(e.status_code)


def kind_of(http: httpx2.Request) -> str:
    _, _, resource, *rest = http.url.path.split("/")
    if resource == "environments":
        return rest[-1]
    if resource == "skills":
        return "skill_content" if rest[-1] == "content" else "skill"
    if resource == "memory_stores":
        return "memory_read" if http.method == "GET" else "memory_write"
    return {SESSION: "get", "stream": "stream", "events": "list" if http.method == "GET" else "send"}[rest[-1]]


def timestamp(at: float | None) -> str | None:
    return None if at is None else (EPOCH + timedelta(seconds=at)).isoformat().replace("+00:00", "Z")


def parse_time(stamped: str) -> datetime:
    return datetime.fromisoformat(stamped.replace("Z", "+00:00"))


def encoded(payload: object) -> str:
    return base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")


def secret_of(token: str) -> str:
    return encoded({"version": 1, "sessions_token": token})


def work_json(item: Item) -> dict[str, object]:
    return {
        "id": item.id,
        "type": "work",
        "environment_id": ENVIRONMENT,
        "state": item.state,
        "data": item.data,
        "created_at": timestamp(-1),
        "metadata": {},
    }


def refusal(status: int, details: object = None) -> httpx2.Response:
    body = {"type": "error", "error": {"type": f"error_{status}", "message": "refused", "details": details}}
    return httpx2.Response(status, json=body, headers={"x-should-retry": "false"})


def agent_with_skills(*ids: str, version: str = "latest") -> dict[str, object]:
    return {"type": "agent", "skills": [{"type": "custom", "skill_id": id, "version": version} for id in ids]}


def skill_response(request: Request) -> httpx2.Response:
    id = request.http.url.path.split("/")[3]
    if request.kind == "skill":
        return httpx2.Response(200, json={"id": "version_1", "name": id, "skill_id": id})
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as file:
        file.writestr(f"{id}/SKILL.md", id)
    return httpx2.Response(200, content=archive.getvalue())
