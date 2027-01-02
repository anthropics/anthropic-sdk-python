from __future__ import annotations

import os
import signal
from pathlib import Path
from collections.abc import Iterator

import pytest
from anyio.from_thread import BlockingPortal, start_blocking_portal

from anthropic import _secure_fs as S

from .flavors import Flavor, Handle

TIME_LIMIT_SECONDS = 300


def still_running(*_: object) -> None:
    # A call that never returns holds a thread, and the end of the run would wait for that thread.
    os.write(2, f"still running after {TIME_LIMIT_SECONDS} s: {os.environ.get('PYTEST_CURRENT_TEST')}\n".encode())
    os._exit(1)


@pytest.fixture(autouse=True)
def process_state() -> Iterator[None]:
    # The modes the module sets must not depend on the umask. One broken open of a fifo blocks for ever.
    umask = os.umask(0)
    handler = signal.signal(signal.SIGALRM, still_running)
    signal.alarm(TIME_LIMIT_SECONDS)
    yield
    signal.alarm(0)
    signal.signal(signal.SIGALRM, handler)
    os.umask(umask)


@pytest.fixture(scope="module", params=[None, "asyncio"], ids=["sync", "asyncio"])
def portal(request: pytest.FixtureRequest) -> Iterator[BlockingPortal | None]:
    if request.param is None:
        yield None
        return
    with start_blocking_portal(request.param) as portal:
        yield portal


@pytest.fixture(params=["anchored", "portable"])
def flavor(request: pytest.FixtureRequest, portal: BlockingPortal | None, monkeypatch: pytest.MonkeyPatch) -> Flavor:
    if request.param == "portable":
        monkeypatch.setattr(S, "anchoring", False)
    return Flavor(request.param, portal)


@pytest.fixture
def base(tmp_path: Path) -> str:
    return os.path.realpath(tmp_path)


@pytest.fixture
def root(flavor: Flavor, base: str) -> Handle:
    os.makedirs(base + "/root/d")
    Path(base + "/root/d/f").write_text("inside")
    Path(base + "/root/a.txt").write_text("A")
    return flavor.at(S.TrustedPath.trust(base + "/root"), replaced_files="keep-permissions")
