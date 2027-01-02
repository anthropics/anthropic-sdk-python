"""`run` applies a schedule of API actions against real workers and `run_poller` against a real poller, through real
clients and on a virtual clock. A schedule is a list of steps `(seconds, action, *args)`, where `action` names a
method of `FakeApi` or of `FakeSession`. Steps at time 0 happen before the workers start.
"""

from __future__ import annotations

import os
import time
import random
import asyncio
import tempfile
import contextlib
from typing import Any, cast
from unittest import mock
from collections.abc import Mapping, Callable, Iterable, Iterator, Sequence
from typing_extensions import override

import anyio
import httpx2
import anyio.to_thread
import anyio.from_thread

from anthropic import Anthropic, APIRequest, Middleware, AsyncAnthropic, APIConnectionError
from anthropic.lib.environments import EnvironmentWorker, iter_work
from anthropic.types.beta.environments import BetaSelfHostedWork

from ._fake_work_api import SESSION, ENVIRONMENT, ENVIRONMENT_KEY, Trace, FakeApi, Variant
from ..tools._fake_sessions_api import (
    Step,
    Disabled,
    Observer,
    FakeSession,
    VirtualClockLoop,
    default_tools,
)


class Schedule:
    def __init__(self, api: FakeApi, steps: Sequence[Step], *, skip_disabled: bool = False) -> None:
        self.api, self.steps, self.skip_disabled = api, steps, skip_disabled
        self.cancellers: dict[str, Callable[[], object]] = {}

    def cancel(self, client: str) -> None:
        self.api.trace.cancelled_at.setdefault(client, self.api.now())
        self.cancellers[client]()

    def apply_first_steps(self) -> None:
        for step in self.steps:
            if step[0] == 0:
                self._apply(*step)

    async def apply_later_steps(self) -> None:
        steps = sorted(self.steps, key=lambda step: step[0])
        for step in steps:
            if step[1] == "wait_until":
                while not step[2](self.api.session.trace) and self.api.now() < steps[-1][0]:
                    await anyio.sleep(0.01)
            elif step[0] > 0:
                blocked_for = sum(end - start for start, end in self.api.trace.blocked)
                await anyio.sleep(max(0, step[0] + blocked_for - self.api.now()))
                self._apply(*step)

    def _apply(self, at: float, *step: Any) -> None:
        candidates: Iterable[Step] = [step] if isinstance(step[0], str) else step[0](self.api)
        for action, *args in candidates:
            owner = next(owner for owner in (self, self.api, self.api.session) if hasattr(owner, action))
            with contextlib.suppress(Disabled) if self.skip_disabled else contextlib.nullcontext():
                getattr(owner, action)(*args)
                self.api.trace.steps.append((at, action, *args))
                return


def run(
    steps: Sequence[Step] = (),
    *,
    until: float = 200,
    workers: Sequence[str] = ("a",),
    handle_item: Mapping[str, Any] | None = None,
    worker: Callable[..., Any] = EnvironmentWorker,
    variant: Variant = Variant(),  # noqa: B008
    latency: float = 0,
    jitter: float = 1,
    skip_disabled: bool = False,
    backend: str = "virtual",
    client_options: Mapping[str, Any] | None = None,
    **worker_options: Any,
) -> Trace:
    """A step's action may be a function of the API that returns candidate actions, and the first one that the API can
    take is applied. `jitter` is where `random.uniform` lands between its bounds.
    """

    async def main(workdir: str) -> Trace:
        api = FakeApi(variant=variant, latency=latency, items=[SESSION])
        cancellations = [(until, "cancel", name) for name in workers]
        schedule = Schedule(api, [*steps, *cancellations], skip_disabled=skip_disabled)

        async def work(name: str, scope: anyio.CancelScope) -> None:
            options: dict[str, Any] = {
                "environment_id": ENVIRONMENT,
                "environment_key": ENVIRONMENT_KEY,
                "workdir": os.path.join(workdir, name),
                "tools": default_tools(api.session, StartRecorder(api, name)),
                **worker_options,
            }
            async with async_client(api, name, client_options) as client:
                with scope, recording_exit(api, name):
                    built = worker(client, **options)
                    await (built.run() if handle_item is None else built.handle_item(**handle_item))

        scopes = {name: anyio.CancelScope() for name in workers}
        schedule.cancellers = {name: scope.cancel for name, scope in scopes.items()}
        schedule.apply_first_steps()
        async with anyio.create_task_group() as tg:
            tg.start_soon(schedule.apply_later_steps)
            async with anyio.create_task_group() as working:
                for name, scope in scopes.items():
                    working.start_soon(work, name, scope)
            tg.cancel_scope.cancel()
        assert not api.session.streams, "a worker did not close an event stream"
        return api.trace

    async def on_virtual_clock(workdir: str) -> Trace:
        with virtual_clock():
            return await main(workdir)

    with tempfile.TemporaryDirectory() as workdir, fixed_jitter(jitter):
        if backend == "virtual":
            return anyio.run(on_virtual_clock, workdir, backend_options={"loop_factory": ThreadAwareClockLoop})
        return anyio.run(main, workdir, backend=backend)


class StartRecorder(Observer):
    def __init__(self, api: FakeApi, worker: str) -> None:
        self.api, self.worker = api, worker

    @override
    def tool_started(self, session: FakeSession, id: str) -> None:
        self.api.trace.starts.append((self.api.now(), self.worker, id))


class Interrupted(BaseException):
    """Interrupts a sync poller, as `KeyboardInterrupt` would."""


def run_poller(
    steps: Sequence[Step] = (),
    *,
    sync: bool,
    until: float = 100,
    items: Sequence[str] = (SESSION,),
    body: Callable[[BetaSelfHostedWork], object] = lambda _: None,
    body_seconds: float = 0,
    jitter: float = 1,
    client_options: Mapping[str, Any] | None = None,
    **poller_options: Any,
) -> Trace:
    async def opened() -> Schedule:
        schedule = Schedule(FakeApi(variant=Variant(), latency=0, items=items), [*steps, (until, "cancel", "a")])
        schedule.apply_first_steps()
        return schedule

    async def async_main() -> Trace:
        schedule = await opened()
        api, scope = schedule.api, anyio.CancelScope()
        schedule.cancellers["a"] = scope.cancel
        async with async_client(api, "a", client_options) as client, anyio.create_task_group() as tg:
            tg.start_soon(schedule.apply_later_steps)
            poller = client.beta.environments.work.poller(
                environment_id=ENVIRONMENT, environment_key=ENVIRONMENT_KEY, **poller_options
            )
            with scope, virtual_clock(), recording_exit(api, "a"):
                async with contextlib.aclosing(cast(Any, poller)):
                    async for item in poller:
                        api.trace.items.append(item)
                        body(item)
                        await anyio.sleep(body_seconds)
            tg.cancel_scope.cancel()
        return api.trace

    def sync_main(loop: asyncio.AbstractEventLoop) -> Trace:
        schedule = loop.run_until_complete(opened())
        api = schedule.api
        api.now = loop.time
        applying = loop.create_task(schedule.apply_later_steps())

        def block(awaitable: Any) -> Any:
            blocked = loop.create_task(awaitable)
            schedule.cancellers["a"] = blocked.cancel
            try:
                return loop.run_until_complete(blocked)
            except asyncio.CancelledError:
                raise Interrupted from None

        def sleep(seconds: float) -> None:
            block(asyncio.sleep(seconds))

        transport = httpx2.MockTransport(lambda request: block(api.handle("a", request)))
        options: dict[str, Any] = {
            "auth_token": ENVIRONMENT_KEY,
            "middleware": [RaisingBugs()],
            **(client_options or {}),
        }
        client = Anthropic(base_url=BASE_URL, http_client=httpx2.Client(transport=transport), **options)
        poller = iter_work(client.beta.environments.work, environment_id=ENVIRONMENT, **poller_options)
        with (
            mock.patch("time.sleep", sleep),
            mock.patch("time.monotonic", loop.time),
            contextlib.suppress(Interrupted),
            recording_exit(api, "a"),
            contextlib.closing(cast(Any, poller)),
        ):
            for item in poller:
                api.trace.items.append(item)
                body(item)
                time.sleep(body_seconds)
        applying.cancel()
        loop.run_until_complete(asyncio.gather(applying, return_exceptions=True))
        return api.trace

    with fixed_jitter(jitter):
        if not sync:
            return anyio.run(async_main, backend_options={"loop_factory": ThreadAwareClockLoop})
        with contextlib.closing(VirtualClockLoop()) as loop:
            return sync_main(loop)


BASE_URL = "http://api.test"


def async_client(api: FakeApi, name: str, options: Mapping[str, Any] | None) -> AsyncAnthropic:
    async def handle(request: httpx2.Request) -> httpx2.Response:
        return await api.handle(name, request)

    http_client = httpx2.AsyncClient(transport=httpx2.MockTransport(handle))
    merged: dict[str, Any] = {"api_key": "api_key", "middleware": [RaisingBugs()], **(options or {})}
    return AsyncAnthropic(base_url=BASE_URL, http_client=http_client, **merged)


class RaisingBugs(Middleware):
    """Raises the exception of a `bug` fault as it is, where the client would report a connection error."""

    @override
    def handle(self, request: APIRequest, call_next: Any) -> Any:
        with self._unwrapping():
            return call_next(request)

    @override
    async def handle_async(self, request: APIRequest, call_next: Any) -> Any:
        with self._unwrapping():
            return await call_next(request)

    @contextlib.contextmanager
    def _unwrapping(self) -> Iterator[None]:
        try:
            yield
        except APIConnectionError as e:
            if isinstance(e.__cause__, ZeroDivisionError):
                raise ZeroDivisionError("bug") from None
            raise


@contextlib.contextmanager
def recording_exit(api: FakeApi, name: str) -> Iterator[None]:
    try:
        yield
    except Exception as e:
        api.trace.errors[name] = e
    finally:
        api.trace.exited[name] = api.now()
        assert not api.bugs, api.bugs


@contextlib.contextmanager
def fixed_jitter(jitter: float) -> Iterator[None]:
    def uniform(low: float, high: float) -> float:
        return low + (high - low) * jitter

    # The client's own retries draw their jitter from the seeded generator.
    random.seed(0)
    with mock.patch("random.uniform", uniform):
        yield


@contextlib.contextmanager
def virtual_clock() -> Iterator[None]:
    """Makes the code that does not read the event loop's clock follow it too, and the clock wait for threads."""
    cast(ThreadAwareClockLoop, asyncio.get_running_loop()).threads = anyio.to_thread.current_default_thread_limiter()
    with (
        mock.patch("time.monotonic", anyio.current_time),
        mock.patch("anthropic.lib.tools._memories.monotonic", anyio.current_time),
    ):
        yield


class ThreadAwareClockLoop(VirtualClockLoop):
    """A virtual clock that does not advance while a worker thread is busy, so that file I/O takes no time."""

    threads: anyio.CapacityLimiter | None = None
    sleeping_threads = 0

    @override
    def advance(self, seconds: float) -> None:
        if self.threads is not None and self.threads.borrowed_tokens > self.sleeping_threads:
            time.sleep(1e-4)
        else:
            super().advance(seconds)


def sleep_in_thread(seconds: float) -> None:
    """Blocks a worker thread while the virtual clock advances."""

    async def sleep() -> None:
        loop = cast(ThreadAwareClockLoop, asyncio.get_running_loop())
        loop.sleeping_threads += 1
        try:
            await anyio.sleep(seconds)
        finally:
            loop.sleeping_threads -= 1

    anyio.from_thread.run(sleep)
