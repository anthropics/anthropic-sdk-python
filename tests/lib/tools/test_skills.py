"""Tests for skill-archive extraction (`anthropic.lib.tools._skills`).

Skill bundles are packaged wrapped in a single directory named after the skill
(e.g. `pdf/SKILL.md`). The extractor must strip that wrapper so files land at
`<dest>/SKILL.md`, not the doubled `<dest>/pdf/SKILL.md`. It must also still
refuse zip-slip / tar-slip members.
"""

from __future__ import annotations

import io
import os
import stat
import errno
import tarfile
import zipfile
from types import SimpleNamespace
from typing import Any, AsyncIterator, cast, get_args
from pathlib import Path, PureWindowsPath
from contextlib import asynccontextmanager
from collections.abc import Callable, Iterator

ArchiveMaker = Callable[[Path, dict[str, bytes]], None]
# Maps an entry name to `(data, unix_mode)` so a test can pin the mode the
# archive records for that member.
ArchiveModeMaker = Callable[[Path, "dict[str, tuple[bytes, int]]"], None]

import anyio
import httpx2
import pytest
from respx import Route, MockRouter

from anthropic import BaseModel, AsyncAnthropic
from anthropic._compat import field_outer_type, get_model_fields
from anthropic.types.beta import BetaManagedAgentsSessionAgent
from anthropic.lib.tools._skills import (
    _within,
    _strip_top,
    _archive_top_dir,
    _extract_skill_archive,
    download_session_skills,
)

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


@pytest.mark.parametrize(
    ("root", "child", "expected"),
    [
        ("C:\\w", "C:\\w", True),
        ("C:\\w", "C:\\w\\x\\y", True),
        ("C:\\", "C:\\w", True),
        ("C:\\w", "C:\\w2", False),
        ("C:\\w", "C:\\", False),
        ("C:\\w", "D:\\w\\x", False),
        ("C:\\w\\k", "C:\\w\\\u212a\\x", False),
        ("C:\\w\\i\u0307", "C:\\w\\\u0130\\x", False),
    ],
)
def test_within_compares_windows_names_exactly(root: str, child: str, expected: bool) -> None:
    assert _within(PureWindowsPath(child), PureWindowsPath(root)) is expected


def _make_zip(path: Path, entries: dict[str, bytes]) -> None:
    with zipfile.ZipFile(path, "w") as zf:
        for name, data in entries.items():
            zf.writestr(name, data)


def _targz_bytes(entries: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tf:
        for name, data in entries.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


def _make_targz(path: Path, entries: dict[str, bytes]) -> None:
    path.write_bytes(_targz_bytes(entries))


def _make_zip_modes(path: Path, entries: dict[str, tuple[bytes, int]]) -> None:
    with zipfile.ZipFile(path, "w") as zf:
        for name, (data, mode) in entries.items():
            info = zipfile.ZipInfo(name)
            # The Unix mode lives in the high 16 bits of `external_attr`.
            info.external_attr = mode << 16
            zf.writestr(info, data)


def _make_targz_modes(path: Path, entries: dict[str, tuple[bytes, int]]) -> None:
    with tarfile.open(path, "w:gz") as tf:
        for name, (data, mode) in entries.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mode = mode
            tf.addfile(info, io.BytesIO(data))


def _tar_file(
    name: str, data: bytes, *, mode: int = 0o644, type: bytes = tarfile.REGTYPE
) -> tuple[tarfile.TarInfo, bytes]:
    info = tarfile.TarInfo(name)
    info.size = len(data)
    info.mode = mode
    info.type = type
    return info, data


def _tar_special(name: str, type: bytes, linkname: str = "") -> tuple[tarfile.TarInfo, bytes]:
    info = tarfile.TarInfo(name)
    info.type = type
    info.linkname = linkname
    if type in (tarfile.CHRTYPE, tarfile.BLKTYPE):
        info.devmajor, info.devminor = 1, 3
    return info, b""


def _make_tar(path: Path, members: list[tuple[tarfile.TarInfo, bytes]]) -> None:
    with tarfile.open(path, "w:gz") as tf:
        for info, data in members:
            tf.addfile(info, io.BytesIO(data))


def _zip_entry(name: str, *, mode: int, create_system: int = 3) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(name)
    info.create_system = create_system
    info.external_attr = mode << 16
    return info


def _make_zip_infos(path: Path, entries: list[tuple[zipfile.ZipInfo, bytes]]) -> None:
    with zipfile.ZipFile(path, "w") as zf:
        for info, data in entries:
            zf.writestr(info, data)


def _assert_only_files_and_dirs(root: Path) -> None:
    for dirpath, dirnames, filenames in os.walk(root):
        for name in (*dirnames, *filenames):
            kind = stat.S_IFMT(os.lstat(Path(dirpath) / name).st_mode)
            assert kind in (stat.S_IFREG, stat.S_IFDIR), f"{Path(dirpath) / name} is neither file nor directory"


def test_archive_top_dir_detection() -> None:
    assert _archive_top_dir(["pdf/SKILL.md", "pdf/scripts/x.py"]) == "pdf"
    assert _archive_top_dir(["pdf/SKILL.md"]) == "pdf"
    # No common single root -> no strip.
    assert _archive_top_dir(["SKILL.md", "scripts/x.py"]) == ""
    assert _archive_top_dir(["a/x", "b/y"]) == ""
    # Only the bare top dir, nothing nested -> nothing to unwrap.
    assert _archive_top_dir(["pdf/"]) == ""
    assert _archive_top_dir([]) == ""


def test_strip_top() -> None:
    assert _strip_top("pdf/SKILL.md", "pdf") == "SKILL.md"
    assert _strip_top("pdf/scripts/x.py", "pdf") == "scripts/x.py"
    assert _strip_top("pdf", "pdf") == ""  # bare top-dir entry
    assert _strip_top("SKILL.md", "") == "SKILL.md"  # no wrapper -> unchanged
    assert _strip_top("other/x", "pdf") == "other/x"  # not under the wrapper


@pytest.mark.parametrize("make", [_make_zip, _make_targz])
def test_extract_strips_skill_wrapper_dir(make: ArchiveMaker, tmp_path: Path) -> None:
    archive = tmp_path / "skill.archive"
    make(
        archive,
        {
            "pdf/SKILL.md": b"# PDF",
            "pdf/scripts/run.py": b"print(1)",
        },
    )
    dest = tmp_path / "skills" / "pdf"
    _extract_skill_archive(archive, dest)

    # Stripped: files land directly under dest, not dest/pdf/.
    assert (dest / "SKILL.md").read_bytes() == b"# PDF"
    assert (dest / "scripts" / "run.py").read_bytes() == b"print(1)"
    assert not (dest / "pdf").exists(), "wrapper dir was not stripped (doubling)"


@pytest.mark.parametrize("make", [_make_zip, _make_targz])
def test_extract_flat_archive_unchanged(make: ArchiveMaker, tmp_path: Path) -> None:
    archive = tmp_path / "skill.archive"
    make(archive, {"SKILL.md": b"# flat", "scripts/run.py": b"x"})
    dest = tmp_path / "skills" / "flat"
    _extract_skill_archive(archive, dest)
    assert (dest / "SKILL.md").read_bytes() == b"# flat"
    assert (dest / "scripts" / "run.py").read_bytes() == b"x"


def test_extract_refuses_zip_slip(tmp_path: Path) -> None:
    archive = tmp_path / "evil.zip"
    _make_zip(archive, {"../escape.txt": b"pwned"})
    dest = tmp_path / "skills" / "x"
    with pytest.raises(ValueError):
        _extract_skill_archive(archive, dest)
    assert not (tmp_path / "skills" / "escape.txt").exists()
    assert not (tmp_path / "escape.txt").exists()


def _mode(p: Path) -> int:
    return stat.S_IMODE(os.stat(p).st_mode)


def test_zip_preserves_executable_bit(tmp_path: Path) -> None:
    archive = tmp_path / "skill.zip"
    _make_zip_modes(
        archive,
        {
            "scripts/run.sh": (b"#!/bin/sh\necho hi\n", 0o755),
            "SKILL.md": (b"# doc", 0o644),
        },
    )
    dest = tmp_path / "skills" / "x"
    _extract_skill_archive(archive, dest)

    exe = _mode(dest / "scripts" / "run.sh")
    doc = _mode(dest / "SKILL.md")
    assert exe & 0o111, "executable bit was dropped on zip extraction"
    assert exe == 0o755
    assert doc & 0o111 == 0
    assert doc == 0o644


def test_zip_without_unix_attrs_is_not_executable(tmp_path: Path) -> None:
    # `writestr` with a plain name records no Unix mode (external_attr == 0);
    # the member must extract non-executable rather than inherit a random mode.
    archive = tmp_path / "skill.zip"
    _make_zip(archive, {"SKILL.md": b"# doc", "scripts/run.sh": b"echo hi"})
    dest = tmp_path / "skills" / "x"
    _extract_skill_archive(archive, dest)

    assert _mode(dest / "SKILL.md") == 0o644
    assert _mode(dest / "scripts" / "run.sh") == 0o644


def test_tar_preserves_executable_bit(tmp_path: Path) -> None:
    archive = tmp_path / "skill.tar.gz"
    _make_targz_modes(
        archive,
        {
            "scripts/run.sh": (b"#!/bin/sh\necho hi\n", 0o755),
            "SKILL.md": (b"# doc", 0o644),
        },
    )
    dest = tmp_path / "skills" / "x"
    _extract_skill_archive(archive, dest)

    exe = _mode(dest / "scripts" / "run.sh")
    doc = _mode(dest / "SKILL.md")
    assert exe & 0o111, "executable bit was dropped on tar extraction"
    assert exe == 0o755
    assert doc & 0o111 == 0
    assert doc == 0o644


@pytest.mark.parametrize("make", [_make_zip_modes, _make_targz_modes])
def test_extract_drops_setuid_setgid_sticky(make: ArchiveModeMaker, tmp_path: Path) -> None:
    # setuid (0o4000) + setgid (0o2000) + sticky (0o1000) on an executable
    # member must never survive extraction; the mode collapses to plain 0o755.
    archive = tmp_path / "skill.archive"
    make(
        archive,
        {
            "scripts/run.sh": (b"#!/bin/sh\n", 0o7755),
            "SKILL.md": (b"# doc", 0o4644),
        },
    )
    dest = tmp_path / "skills" / "x"
    _extract_skill_archive(archive, dest)

    exe = _mode(dest / "scripts" / "run.sh")
    doc = _mode(dest / "SKILL.md")
    assert exe & 0o7000 == 0, "setuid/setgid/sticky leaked onto executable member"
    assert exe == 0o755
    # A non-executable member with setuid set must also drop the bit.
    assert doc & 0o7000 == 0
    assert doc == 0o644


def test_tar_special_members_are_skipped(tmp_path: Path) -> None:
    archive = tmp_path / "skill.tar.gz"
    _make_tar(
        archive,
        [
            _tar_file("pdf/SKILL.md", b"# PDF"),
            _tar_file("pdf/scripts/run.sh", b"#!/bin/sh\n", mode=0o755),
            _tar_file("pdf/old", b"v7", type=tarfile.AREGTYPE),
            _tar_special("pdf/abs", tarfile.SYMTYPE, "/etc/passwd"),
            _tar_special("pdf/rel", tarfile.SYMTYPE, "SKILL.md"),
            _tar_special("pdf/hl", tarfile.LNKTYPE, "pdf/SKILL.md"),
            _tar_special("pdf/fifo", tarfile.FIFOTYPE),
            _tar_special("pdf/dev", tarfile.CHRTYPE),
        ],
    )
    dest = tmp_path / "skills" / "pdf"
    _extract_skill_archive(archive, dest)

    assert (dest / "SKILL.md").read_bytes() == b"# PDF"
    assert (dest / "old").read_bytes() == b"v7"
    assert _mode(dest / "scripts" / "run.sh") == 0o755
    for name in ("abs", "rel", "hl", "fifo", "dev", "pdf"):
        assert not os.path.lexists(dest / name), name
    _assert_only_files_and_dirs(dest)
    assert sorted(os.listdir(tmp_path)) == ["skill.tar.gz", "skills"]
    assert os.listdir(tmp_path / "skills") == ["pdf"]


def test_zip_unix_special_entries_are_skipped_not_written_as_files(tmp_path: Path) -> None:
    archive = tmp_path / "skill.zip"
    _make_zip_infos(
        archive,
        [
            (_zip_entry("pdf/SKILL.md", mode=0o644), b"# PDF"),
            (_zip_entry("pdf/lnk", mode=stat.S_IFLNK | 0o777), b"/etc/passwd"),
            (_zip_entry("pdf/fifo", mode=stat.S_IFIFO | 0o644), b""),
        ],
    )
    dest = tmp_path / "skills" / "pdf"
    _extract_skill_archive(archive, dest)

    assert (dest / "SKILL.md").read_bytes() == b"# PDF"
    assert not os.path.lexists(dest / "lnk")
    assert not os.path.lexists(dest / "fifo")
    _assert_only_files_and_dirs(dest)


def test_zip_non_unix_host_type_bits_are_plain_data(tmp_path: Path) -> None:
    """Only a Unix creator host makes `external_attr` a mode; the same bits
    from a FAT/NTFS archiver describe an ordinary file."""
    archive = tmp_path / "skill.zip"
    _make_zip_infos(
        archive,
        [
            (_zip_entry("pdf/SKILL.md", mode=0o644, create_system=0), b"# PDF"),
            (_zip_entry("pdf/lnk", mode=stat.S_IFLNK | 0o777, create_system=0), b"/etc/passwd"),
        ],
    )
    dest = tmp_path / "skills" / "pdf"
    _extract_skill_archive(archive, dest)

    assert stat.S_ISREG(os.lstat(dest / "lnk").st_mode)
    assert (dest / "lnk").read_bytes() == b"/etc/passwd"


def test_tar_top_level_special_does_not_defeat_wrapper_stripping(tmp_path: Path) -> None:
    archive = tmp_path / "skill.tar.gz"
    _make_tar(archive, [_tar_special("link", tarfile.SYMTYPE, "/tmp"), _tar_file("pdf/SKILL.md", b"# PDF")])
    dest = tmp_path / "skills" / "pdf"
    _extract_skill_archive(archive, dest)

    assert (dest / "SKILL.md").read_bytes() == b"# PDF"
    assert not (dest / "pdf").exists()
    assert not os.path.lexists(dest / "link")


def test_tar_pax_global_header_is_not_extracted(tmp_path: Path) -> None:
    """`git archive` tarballs start with a PAX global header; it is metadata,
    not a member, and must neither appear on disk nor stop wrapper stripping."""
    archive = tmp_path / "skill.tar"
    with tarfile.open(archive, "w", format=tarfile.PAX_FORMAT, pax_headers={"comment": "0123abcd"}) as tf:
        info, data = _tar_file("pdf/SKILL.md", b"# PDF")
        tf.addfile(info, io.BytesIO(data))
    dest = tmp_path / "skills" / "pdf"
    _extract_skill_archive(archive, dest)

    assert sorted(os.listdir(dest)) == ["SKILL.md"]


def test_zip_entries_without_type_bits_are_regular_files(tmp_path: Path) -> None:
    archive = tmp_path / "skill.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr(_zip_entry("pdf/scripts/run.sh", mode=0o755), b"#!/bin/sh\n")
        zf.writestr("pdf/SKILL.md", b"# PDF")
    dest = tmp_path / "skills" / "pdf"
    _extract_skill_archive(archive, dest)

    assert (dest / "SKILL.md").read_bytes() == b"# PDF"
    assert _mode(dest / "scripts" / "run.sh") == 0o755


def test_zip_unix_directory_bits_without_trailing_slash_make_a_directory(tmp_path: Path) -> None:
    archive = tmp_path / "skill.zip"
    _make_zip_infos(
        archive,
        [
            (_zip_entry("pdf/SKILL.md", mode=0o644), b"# PDF"),
            (_zip_entry("pdf/sub", mode=stat.S_IFDIR | 0o755), b""),
        ],
    )
    dest = tmp_path / "skills" / "pdf"
    _extract_skill_archive(archive, dest)

    assert (dest / "sub").is_dir()


def test_tar_path_screen_applies_to_skipped_members(tmp_path: Path) -> None:
    """A member that would be skipped for its type is still subject to the
    path-traversal screen, so the archive is refused as a whole."""
    archive = tmp_path / "sub" / "skill.tar.gz"
    archive.parent.mkdir()
    _make_tar(archive, [_tar_special("../x", tarfile.SYMTYPE, "/etc/passwd"), _tar_file("pdf/SKILL.md", b"# PDF")])
    dest = tmp_path / "sub" / "skills" / "pdf"
    with pytest.raises(ValueError):
        _extract_skill_archive(archive, dest)
    assert not (dest / "SKILL.md").exists()
    assert not os.path.lexists(dest.parent / "x")
    assert not os.path.lexists(tmp_path / "sub" / "x")
    assert not os.path.lexists(tmp_path / "x")


class _FakeVersions:
    """Records the version each endpoint was addressed by; `download` streams a real archive."""

    def __init__(self, archive: Path) -> None:
        self.retrieves: list[str] = []
        self.downloads: list[str] = []
        self.with_streaming_response = SimpleNamespace(download=self._download)
        self._archive = archive

    async def retrieve(self, version: str, *, skill_id: str) -> Any:
        self.retrieves.append(f"{skill_id}@{version}")
        return SimpleNamespace(id="skillver_123", name="pdf")

    @asynccontextmanager
    async def _download(self, version: str, *, skill_id: str) -> AsyncIterator[Any]:
        self.downloads.append(f"{skill_id}@{version}")
        archive = self._archive

        async def stream_to_file(dest: str) -> None:
            Path(dest).write_bytes(archive.read_bytes())

        yield SimpleNamespace(stream_to_file=stream_to_file)


async def test_download_retrieves_by_configured_version_and_downloads_by_returned_id(tmp_path: Path) -> None:
    archive = tmp_path / "skill.tar.gz"
    _make_targz(archive, {"pdf/SKILL.md": b"# PDF"})
    versions = _FakeVersions(archive)
    client = cast(Any, SimpleNamespace(beta=SimpleNamespace(skills=SimpleNamespace(versions=versions))))
    skills = [SimpleNamespace(skill_id="skill_01", version="latest")]
    session = cast(Any, SimpleNamespace(agent=SimpleNamespace(skills=skills, multiagent=None)))
    work = tmp_path / "work"
    work.mkdir()
    created = await download_session_skills(client, workdir=work, session=session)
    assert versions.retrieves == ["skill_01@latest"]
    assert versions.downloads == ["skill_01@skillver_123"]
    assert created == [(work / "skills" / "pdf").resolve()]
    assert (work / "skills" / "pdf" / "SKILL.md").read_text() == "# PDF"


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


def _mock_skill(respx_mock: MockRouter, skill_id: str, *, name: str) -> Route:
    """Mocks the lookup of the skill's version, and returns the route of its download."""
    respx_mock.get(f"/v1/skills/{skill_id}/versions/1").mock(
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
    skills = [SimpleNamespace(skill_id=i, version="1") for i in skill_ids]
    return SimpleNamespace(agent=SimpleNamespace(skills=skills, multiagent=None))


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
        pytest.param(
            httpx2.Response(200, content=_targz_bytes({"pdf/SKILL.md": b"# bad", "pdf/../../x": b"x"})),
            id="rejected-member",
        ),
        pytest.param(
            httpx2.Response(200, content=_targz_bytes({"pdf/SKILL.md": b"# bad", "pdf/a": b"x", "pdf/a/b": b"x"})),
            id="fails-partway",
        ),
    ],
)
async def test_failed_skill_keeps_the_directory_it_would_have_replaced(
    tmp_path: Path, async_client: AsyncAnthropic, respx_mock: MockRouter, failing_download: httpx2.Response
) -> None:
    good_download = httpx2.Response(200, content=_targz_bytes({"pdf/SKILL.md": b"# PDF"}))
    _mock_skill(respx_mock, "skill_01", name="pdf").mock(return_value=good_download)
    _mock_skill(respx_mock, "skill_02", name="pdf").mock(return_value=failing_download)
    skills = tmp_path / "skills"

    await download_session_skills(async_client, workdir=tmp_path, session=_session_with_skills("skill_01"))
    created = await download_session_skills(async_client, workdir=tmp_path, session=_session_with_skills("skill_02"))

    assert created == []
    assert os.listdir(skills) == ["pdf"]
    assert os.listdir(skills / "pdf") == ["SKILL.md"]
    assert (skills / "pdf" / "SKILL.md").read_text() == "# PDF"


@pytest.mark.respx(base_url=base_url)
@pytest.mark.parametrize(
    "rename_error, kept", [(None, "# second"), (errno.EXDEV, "# second"), (errno.EACCES, "# first")]
)
async def test_download_replaces_a_directory_that_is_already_there(
    tmp_path: Path,
    async_client: AsyncAnthropic,
    respx_mock: MockRouter,
    monkeypatch: pytest.MonkeyPatch,
    rename_error: int | None,
    kept: str,
) -> None:
    first = httpx2.Response(200, content=_targz_bytes({"pdf/SKILL.md": b"# first", "pdf/only-first.txt": b"x"}))
    second = httpx2.Response(200, content=_targz_bytes({"pdf/SKILL.md": b"# second"}))
    _mock_skill(respx_mock, "skill_01", name="pdf").mock(return_value=first)
    _mock_skill(respx_mock, "skill_02", name="pdf").mock(return_value=second)
    skills = tmp_path / "skills"
    rename = Path.rename

    def rename_or_fail(source: Path, target: Path) -> Path:
        if rename_error is not None and source.name == "pdf":
            raise OSError(rename_error, os.strerror(rename_error))
        return rename(source, target)

    await download_session_skills(async_client, workdir=tmp_path, session=_session_with_skills("skill_01"))
    monkeypatch.setattr(Path, "rename", rename_or_fail)
    await download_session_skills(async_client, workdir=tmp_path, session=_session_with_skills("skill_02"))

    assert os.listdir(skills) == ["pdf"]
    assert (skills / "pdf" / "only-first.txt").exists() == (kept == "# first")
    assert (skills / "pdf" / "SKILL.md").read_text() == kept


@pytest.mark.respx(base_url=base_url, assert_all_called=False)
@pytest.mark.parametrize(
    "first, kept, skipped",
    [(_targz_bytes({"pdf/SKILL.md": b"# first"}), "# first", True), (b"not an archive", "# second", False)],
    ids=["extracted", "cannot-be-extracted"],
)
async def test_skill_is_skipped_only_if_an_earlier_skill_with_its_name_was_extracted(
    tmp_path: Path,
    async_client: AsyncAnthropic,
    respx_mock: MockRouter,
    caplog: pytest.LogCaptureFixture,
    first: bytes,
    kept: str,
    skipped: bool,
) -> None:
    _mock_skill(respx_mock, "skill_01", name="pdf").mock(return_value=httpx2.Response(200, content=first))
    second = _mock_skill(respx_mock, "skill_02", name="pdf")
    second.mock(return_value=httpx2.Response(200, content=_targz_bytes({"pdf/SKILL.md": b"# second"})))

    await download_session_skills(async_client, workdir=tmp_path, session=_session_with_skills("skill_01", "skill_02"))

    assert second.called != skipped
    assert (tmp_path / "skills" / "pdf" / "SKILL.md").read_text() == kept
    assert ("an earlier skill has the name 'pdf'; skipping skill_id=skill_02" in caplog.text) == skipped


@pytest.mark.parametrize("cross_device", [False, True])
@pytest.mark.parametrize("rollback_fails", [False, True])
async def test_failed_skill_promotion_preserves_previous_contents(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    rollback_fails: bool,
    cross_device: bool,
) -> None:
    archive = tmp_path / "skill.tar.gz"
    _make_targz(archive, {"pdf/SKILL.md": b"# new"})
    versions = _FakeVersions(archive)
    client = cast(Any, SimpleNamespace(beta=SimpleNamespace(skills=SimpleNamespace(versions=versions))))
    dest = tmp_path / "skills" / "pdf"
    dest.mkdir(parents=True)
    (dest / "SKILL.md").write_text("# previous")
    rename = anyio.Path.rename

    async def fail_promotion(path: anyio.Path, target: Any) -> anyio.Path:
        if cross_device and Path(path) == dest:
            raise OSError(errno.EXDEV, os.strerror(errno.EXDEV))
        if path.name == "stage":
            raise OSError("promotion failed")
        if rollback_fails and path.name == "replaced":
            raise OSError("rollback failed")
        return await rename(path, target)

    monkeypatch.setattr(anyio.Path, "rename", fail_promotion)
    created = await download_session_skills(client, workdir=tmp_path, session=_session_with_skills("skill_01"))

    assert created == []
    assert "promotion failed" in caplog.text
    if rollback_fails:
        backups = list(dest.parent.glob(".skill-*/replaced/SKILL.md"))
        assert len(backups) == 1
        assert backups[0].read_text() == "# previous"
        assert str(backups[0].parent) in caplog.text
    else:
        assert (dest / "SKILL.md").read_text() == "# previous"
        assert os.listdir(dest.parent) == ["pdf"]


async def test_cancellation_during_skill_replacement_finishes_the_swap(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    archive = tmp_path / "skill.tar.gz"
    _make_targz(archive, {"pdf/SKILL.md": b"# new"})
    versions = _FakeVersions(archive)
    client = cast(Any, SimpleNamespace(beta=SimpleNamespace(skills=SimpleNamespace(versions=versions))))
    dest = tmp_path / "skills" / "pdf"
    dest.mkdir(parents=True)
    (dest / "SKILL.md").write_text("# previous")
    rename = anyio.Path.rename

    with anyio.CancelScope() as scope:

        async def cancel_after_previous_directory_moves(path: anyio.Path, target: Any) -> anyio.Path:
            result = await rename(path, target)
            if Path(path) == dest:
                scope.cancel()
            return result

        monkeypatch.setattr(anyio.Path, "rename", cancel_after_previous_directory_moves)
        await download_session_skills(client, workdir=tmp_path, session=_session_with_skills("skill_01"))

    assert scope.cancel_called
    assert (dest / "SKILL.md").read_text() == "# new"
    assert os.listdir(dest.parent) == ["pdf"]


@pytest.mark.respx(base_url=base_url, assert_all_called=False)
async def test_cancelled_download_leaves_nothing_in_the_skills_directory(
    tmp_path: Path, async_client: AsyncAnthropic, respx_mock: MockRouter
) -> None:
    downloading = anyio.Event()

    async def hang(_request: httpx2.Request) -> httpx2.Response:
        downloading.set()
        await anyio.sleep_forever()
        return httpx2.Response(200)

    async def download() -> None:
        await download_session_skills(async_client, workdir=tmp_path, session=_session_with_skills("skill_01"))

    _mock_skill(respx_mock, "skill_01", name="pdf").mock(side_effect=hang)

    async with anyio.create_task_group() as tg:
        tg.start_soon(download)
        await downloading.wait()
        tg.cancel_scope.cancel()

    assert os.listdir(tmp_path / "skills") == []
