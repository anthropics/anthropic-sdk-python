from __future__ import annotations

from pathlib import Path

import anyio
import pytest

import anthropic.lib.tools._memories as memories_mod
from anthropic.lib.tools._memories import SessionMemoryStores

from .conftest import run_sync
from ._fake_anthropic import _status_error, fake_anthropic


@pytest.mark.asyncio()
@pytest.mark.parametrize("pull", [True, False], ids=["pull", "flush"])
async def test_sync_bounds_tasks_as_well_as_requests(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pull: bool
) -> None:
    limit = 2
    monkeypatch.setattr(memories_mod, "_FETCH_CONCURRENCY" if pull else "_UPLOAD_CONCURRENCY", limit)
    client, server = fake_anthropic({})
    stores = SessionMemoryStores(client, workdir=tmp_path)
    await stores.download(await client.beta.sessions.retrieve("s1"))
    local = tmp_path / "memory" / "notes"
    files = {f"file-{i}.md": str(i) for i in range(32)}
    siblings: list[int] = []

    def observe(_path: str) -> None:
        if not siblings:
            parent = anyio.get_current_task().parent_id
            siblings.append(sum(task.parent_id == parent for task in anyio.get_running_tasks()))

    if pull:
        server.fetch_hook = observe
        for path, content in files.items():
            server.write(path, content)
        await run_sync(stores)
        assert {path: (local / path).read_text() for path in files} == files
    else:

        async def observe_upload(path: str) -> None:
            observe(path)

        server.upload_hook = observe_upload
        for path, content in files.items():
            (local / path).write_text(content)
        await stores.flush_writes()
        assert server.files == files

    assert siblings and siblings[0] <= limit


@pytest.mark.asyncio()
@pytest.mark.parametrize("status", [404, 500])
async def test_failed_fetch_does_not_strand_pending_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, status: int
) -> None:
    monkeypatch.setattr(memories_mod, "_FETCH_CONCURRENCY", 1)
    client, server = fake_anthropic({})
    stores = SessionMemoryStores(client, workdir=tmp_path)
    await stores.download(await client.beta.sessions.retrieve("s1"))
    for name in ("a.md", "b.md", "c.md"):
        server.write(name, name)

    def fail_first(_path: str) -> None:
        if len(server.content_fetches) == 1:
            raise _status_error(status)

    server.fetch_hook = fail_first
    await run_sync(stores)
    first, *others = server.content_fetches
    local = tmp_path / "memory" / "notes"
    assert set(others) == set(server.files) - {first}
    assert all((local / path).read_text() == path for path in others)
    assert not (local / first).exists()

    server.content_fetches.clear()
    server.fetch_hook = None
    await run_sync(stores)
    assert server.content_fetches == [first]
    assert (local / first).read_text() == first
