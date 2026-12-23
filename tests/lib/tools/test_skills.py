"""Tests for the download of a session's skills (`anthropic.lib.tools._skills`).

Skill bundles are packaged wrapped in a single directory named after the skill
(e.g. `pdf/SKILL.md`). The extractor must strip that wrapper so files land at
`<dest>/SKILL.md`, not the doubled `<dest>/pdf/SKILL.md`.
"""

from __future__ import annotations

import io
import os
import zipfile
from types import SimpleNamespace
from typing import Any, get_args
from pathlib import Path
from collections.abc import Iterator

import anyio
import httpx2
import pytest
from respx import Route, MockRouter

from anthropic import BaseModel, AsyncAnthropic
from anthropic._compat import field_outer_type, get_model_fields
from anthropic._secure_fs import Root, SecureFSError
from anthropic.types.beta import BetaManagedAgentsSessionAgent
from anthropic.lib.tools._skills import download_session_skills

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


def _zip(
    entries: dict[str, str], *, declared_size: int | None = None, compress_type: int = zipfile.ZIP_DEFLATED
) -> httpx2.Response:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in entries.items():
            info = zipfile.ZipInfo(name)
            # The Unix mode lives in the high 16 bits.
            info.external_attr = (0o7755 if name.endswith(".sh") else 0o644) << 16
            archive.writestr(info, content, compress_type)
            info.file_size = declared_size or info.file_size
    return httpx2.Response(200, content=buffer.getvalue())


def _mock_skill(respx_mock: MockRouter, skill_id: str, *, name: str = "pdf") -> Route:
    """Mocks the lookup of the skill's version, and returns the route of its download."""
    respx_mock.get(f"/v1/skills/{skill_id}/versions/latest").mock(
        return_value=httpx2.Response(
            200,
            json={
                "id": "1",
                "created_at": "2026-01-01T00:00:00Z",
                "description": "A skill",
                "name": name,
                "skill_id": skill_id,
                "type": "skill_version",
            },
        )
    )
    return respx_mock.get(f"/v1/skills/{skill_id}/versions/1/content")


def _session_with_skills(*skill_ids: str) -> Any:
    skills = [SimpleNamespace(skill_id=i, version="latest") for i in skill_ids]
    return SimpleNamespace(agent=SimpleNamespace(skills=skills, multiagent=None))


@pytest.mark.respx(base_url=base_url)
@pytest.mark.parametrize("wrapper", ["pdf/", "./pdf/", ""])
async def test_download_extracts_the_archive_without_its_wrapper_directory(
    tmp_path: Path, async_client: AsyncAnthropic, respx_mock: MockRouter, wrapper: str
) -> None:
    files = {"SKILL.md": "# PDF", "scripts/": "", "scripts/run.sh": "#!/bin/sh\n"}
    _mock_skill(respx_mock, "skill_01").mock(return_value=_zip({wrapper + name: text for name, text in files.items()}))

    created = await download_session_skills(async_client, workdir=tmp_path, session=_session_with_skills("skill_01"))

    skill = (tmp_path / "skills" / "pdf").resolve()
    assert created == [skill]
    assert sorted(os.listdir(skill)) == ["SKILL.md", "scripts"]
    assert (skill / "SKILL.md").read_text() == "# PDF"
    assert (skill / "scripts" / "run.sh").read_text() == "#!/bin/sh\n"
    assert (skill / "SKILL.md").stat().st_mode & 0o7777 == 0o600
    assert (skill / "scripts" / "run.sh").stat().st_mode & 0o7777 == 0o700


@pytest.mark.respx(base_url=base_url)
async def test_skill_whose_name_is_no_file_name_is_not_installed(
    tmp_path: Path, async_client: AsyncAnthropic, respx_mock: MockRouter
) -> None:
    _mock_skill(respx_mock, "skill_01", name="a/b").mock(return_value=_zip({"pdf/SKILL.md": "# PDF"}))

    workdir = tmp_path / "workdir"
    created = await download_session_skills(async_client, workdir=workdir, session=_session_with_skills("skill_01"))

    assert created == []
    assert list(tmp_path.rglob("SKILL.md")) == []


def _paths_to_skills(type_: Any, path: str = "") -> Iterator[str]:
    if not (isinstance(type_, type) and issubclass(type_, BaseModel)):
        for argument in get_args(type_):
            yield from _paths_to_skills(argument, path)
        return

    fields = get_model_fields(type_)
    variants = get_args(field_outer_type(fields["type"])) if "type" in fields else ()
    for name, field in fields.items():
        inner = f"{path}<{'|'.join(variants)}>.{name}"
        yield from [inner] if name == "skills" else _paths_to_skills(field_outer_type(field), inner)


def test_skills_with_subagents_tracks_generated_api_types() -> None:
    assert set(_paths_to_skills(BetaManagedAgentsSessionAgent)) == {
        "<agent>.skills",
        "<agent>.multiagent<coordinator>.agents<agent>.skills",
        "<agent>.multiagent<multiagent_20261001>.subagents<enabled>.predefined_agents<agent>.skills",
        "<agent>.multiagent<multiagent_20261001>.workflows<enabled>.predefined_agents<agent>.skills",
    }, "update `skills_with_subagents` in `lib/tools/_skills.py`"


@pytest.mark.respx(base_url=base_url)
@pytest.mark.parametrize(
    "failing_download",
    [
        pytest.param(
            httpx2.Response(
                400, json={"type": "error", "error": {"type": "invalid_request_error", "message": "Bad request"}}
            ),
            id="bad-request",
        ),
        pytest.param(httpx2.Response(200, content=b"not an archive"), id="not-an-archive"),
        pytest.param(_zip({"pdf/SKILL.md": "# bad", "pdf/../pdf/x": "x"}), id="rejected-member"),
        pytest.param(_zip({"pdf/SKILL.md": "# bad", "pdf/a": "x", "pdf/a/b": "x"}), id="fails-partway"),
        pytest.param(_zip({"pdf/SKILL.md": "# bad"}, declared_size=2**30 + 1), id="too-large"),
        pytest.param(_zip({"pdf/SKILL.md": "# bad"}, compress_type=zipfile.ZIP_BZIP2), id="bzip2"),
    ],
)
async def test_failed_skill_keeps_the_directory_it_would_have_replaced(
    tmp_path: Path, async_client: AsyncAnthropic, respx_mock: MockRouter, failing_download: httpx2.Response
) -> None:
    good_download = _zip({"pdf/SKILL.md": "# PDF"})
    _mock_skill(respx_mock, "skill_01").mock(return_value=good_download)
    _mock_skill(respx_mock, "skill_02").mock(return_value=failing_download)
    skills = tmp_path / "skills"

    await download_session_skills(async_client, workdir=tmp_path, session=_session_with_skills("skill_01"))
    created = await download_session_skills(async_client, workdir=tmp_path, session=_session_with_skills("skill_02"))

    assert created == []
    assert os.listdir(skills) == ["pdf"]
    assert os.listdir(skills / "pdf") == ["SKILL.md"]
    assert (skills / "pdf" / "SKILL.md").read_text() == "# PDF"


@pytest.mark.respx(base_url=base_url)
@pytest.mark.parametrize("rename_error, kept", [(None, "# second"), ("EXDEV", "# second"), ("EACCES", "# first")])
async def test_download_replaces_a_directory_that_is_already_there(
    tmp_path: Path,
    async_client: AsyncAnthropic,
    respx_mock: MockRouter,
    monkeypatch: pytest.MonkeyPatch,
    rename_error: str | None,
    kept: str,
) -> None:
    first = _zip({"pdf/SKILL.md": "# first", "pdf/only-first.txt": "x"})
    _mock_skill(respx_mock, "skill_01").mock(return_value=first)
    _mock_skill(respx_mock, "skill_02").mock(return_value=_zip({"pdf/SKILL.md": "# second"}))
    skills = tmp_path / "skills"
    rename = Root.rename

    def rename_or_fail(root: Root, source: str, destination: str) -> None:
        if rename_error is not None and source == "pdf":
            raise SecureFSError("io", source, errno=rename_error)
        rename(root, source, destination)

    await download_session_skills(async_client, workdir=tmp_path, session=_session_with_skills("skill_01"))
    monkeypatch.setattr(Root, "rename", rename_or_fail)
    await download_session_skills(async_client, workdir=tmp_path, session=_session_with_skills("skill_02"))

    assert os.listdir(skills) == ["pdf"]
    assert (skills / "pdf" / "only-first.txt").exists() == (kept == "# first")
    assert (skills / "pdf" / "SKILL.md").read_text() == kept


@pytest.mark.respx(base_url=base_url, assert_all_called=False)
@pytest.mark.parametrize(
    "first, kept, skipped",
    [
        (_zip({"pdf/SKILL.md": "# first"}), "# first", True),
        (httpx2.Response(200, content=b"not an archive"), "# second", False),
    ],
    ids=["extracted", "cannot-be-extracted"],
)
async def test_skill_is_skipped_only_if_an_earlier_skill_with_its_name_was_extracted(
    tmp_path: Path,
    async_client: AsyncAnthropic,
    respx_mock: MockRouter,
    caplog: pytest.LogCaptureFixture,
    first: httpx2.Response,
    kept: str,
    skipped: bool,
) -> None:
    _mock_skill(respx_mock, "skill_01").mock(return_value=first)
    second = _mock_skill(respx_mock, "skill_02")
    second.mock(return_value=_zip({"pdf/SKILL.md": "# second"}))

    await download_session_skills(async_client, workdir=tmp_path, session=_session_with_skills("skill_01", "skill_02"))

    assert second.called != skipped
    assert (tmp_path / "skills" / "pdf" / "SKILL.md").read_text() == kept
    assert ("an earlier skill has the name 'pdf'; skipping skill_id=skill_02" in caplog.text) == skipped


@pytest.mark.respx(base_url=base_url, assert_all_called=False)
async def test_cancelled_download_leaves_nothing_behind(
    tmp_path: Path, async_client: AsyncAnthropic, respx_mock: MockRouter
) -> None:
    downloading = anyio.Event()

    async def hang(_request: httpx2.Request) -> httpx2.Response:
        downloading.set()
        await anyio.sleep_forever()
        return httpx2.Response(200)

    async def download() -> None:
        await download_session_skills(async_client, workdir=tmp_path, session=_session_with_skills("skill_01"))

    _mock_skill(respx_mock, "skill_01").mock(side_effect=hang)

    async with anyio.create_task_group() as tg:
        tg.start_soon(download)
        await downloading.wait()
        tg.cancel_scope.cancel()

    assert os.listdir(tmp_path) == []


@pytest.mark.respx(base_url=base_url)
async def test_download_fetches_skills_concurrently(
    async_client: AsyncAnthropic, respx_mock: MockRouter, tmp_path: Path
) -> None:
    first_entered = anyio.Event()
    second_entered = anyio.Event()

    def _version_json(skill_id: str, name: str) -> dict[str, str]:
        return {
            "id": "1",
            "created_at": "2026-01-01T00:00:00Z",
            "description": "A skill",
            "name": name,
            "skill_id": skill_id,
            "type": "skill_version",
        }

    async def retrieve_first(_request: object) -> httpx2.Response:
        first_entered.set()
        with anyio.fail_after(2):
            await second_entered.wait()
        return httpx2.Response(200, json=_version_json("skill_01", "first"))

    async def retrieve_second(_request: object) -> httpx2.Response:
        second_entered.set()
        with anyio.fail_after(2):
            await first_entered.wait()
        return httpx2.Response(200, json=_version_json("skill_02", "second"))

    respx_mock.get("/v1/skills/skill_01/versions/latest").mock(side_effect=retrieve_first)
    respx_mock.get("/v1/skills/skill_02/versions/latest").mock(side_effect=retrieve_second)
    respx_mock.get("/v1/skills/skill_01/versions/1/content").mock(
        return_value=_zip({"first/SKILL.md": "one"})
    )
    respx_mock.get("/v1/skills/skill_02/versions/1/content").mock(
        return_value=_zip({"second/SKILL.md": "two"})
    )

    result = await download_session_skills(
        async_client, workdir=tmp_path, session=_session_with_skills("skill_01", "skill_02")
    )
    assert [p.name for p in result] == ["first", "second"]


@pytest.mark.respx(base_url=base_url)
async def test_download_partial_fetch_failure_installs_remaining_skills(
    async_client: AsyncAnthropic, respx_mock: MockRouter, tmp_path: Path
) -> None:
    respx_mock.get("/v1/skills/skill_01/versions/latest").respond(status_code=500)
    respx_mock.get("/v1/skills/skill_02/versions/latest").respond(
        json={
            "id": "1",
            "created_at": "2026-01-01T00:00:00Z",
            "description": "A skill",
            "name": "broken_dl",
            "skill_id": "skill_02",
            "type": "skill_version",
        }
    )
    respx_mock.get("/v1/skills/skill_02/versions/1/content").respond(status_code=500)
    _mock_skill(respx_mock, "skill_03", name="good").mock(
        return_value=_zip({"good/SKILL.md": "ok"})
    )

    result = await download_session_skills(
        async_client, workdir=tmp_path, session=_session_with_skills("skill_01", "skill_02", "skill_03")
    )
    assert [p.name for p in result] == ["good"]
