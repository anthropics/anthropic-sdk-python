"""Skill download + archive extraction for the agent toolset.

Split out from `agent_toolset` because fetching a session agent's skills and
safely unpacking a (possibly third-party) archive is a distinct concern from the
tool implementations themselves.
"""

from __future__ import annotations

import io
import os
import uuid
import logging
from typing import TYPE_CHECKING
from pathlib import Path
from zipfile import ZIP_STORED, ZIP_DEFLATED, ZipFile
from contextlib import suppress
from collections.abc import Iterable, Iterator

import anyio
from anyio.to_thread import run_sync

from ..._secure_fs import Root, TreeDir, TreeFile, TreeEntry, TrustedPath, SecureFSError

if TYPE_CHECKING:
    from ..._client import AsyncAnthropic
    from ...types.beta import BetaManagedAgentsSession, BetaManagedAgentsSessionAgent
    from ...types.beta.skills import BetaSkillVersion
    from ...types.beta.beta_managed_agents_session_agent import Skill

__all__ = ["download_session_skills"]

log = logging.getLogger("anthropic.lib.tools.agent_toolset")

MAX_UNPACKED_ENTRIES = 10_000
MAX_UNPACKED_BYTES = 1024 * 1024 * 1024
MAX_CONCURRENT_DOWNLOADS = 8


async def download_session_skills(
    client: AsyncAnthropic,
    *,
    workdir: str | os.PathLike[str],
    session: BetaManagedAgentsSession | None = None,
    session_id: str | None = None,
) -> list[Path]:
    """Download the skills of the session's agent and its subagents into `{workdir}/skills/<name>/`.

    Reads the resolved agent off `session`, and for each skill fetches its
    files via `client.beta.skills.versions.download` and extracts the zip archive
    into a directory named after the skill. A failure on one skill is logged,
    leaves a directory already at its destination as it was, and does not block
    the others. A skill is skipped if an earlier one was extracted to its directory.

    Pass `session`. A session's resources cannot change while it runs, so the
    caller fetches it once and shares that snapshot with the memory-store
    download — the two can then never disagree about the attached resources.

    `session_id` is deprecated: it costs an extra `sessions.retrieve` round
    trip on every call, and a caller that uses it for both this and the
    memory-store download fetches the session twice. It remains supported for
    callers written before `session` existed.

    Returns the list of skill directories that were created, so the caller can
    remove them when the workdir is torn down.
    """
    if session is None:
        if session_id is None:
            raise ValueError("download_session_skills: pass session (preferred) or session_id")
        log.warning(
            "download_session_skills(session_id=...) is deprecated and costs an extra session fetch; "
            "fetch the session once and pass session= instead"
        )
        # The sessions/skills resources inject their anthropic-beta headers
        # (managed-agents / skills) themselves — no need to pass `betas=` here.
        session = await client.beta.sessions.retrieve(session_id)
    skills = list(skills_with_subagents(session.agent))
    versions: list[BetaSkillVersion | None] = [None] * len(skills)
    limiter = anyio.CapacityLimiter(MAX_CONCURRENT_DOWNLOADS)

    async def fetch_version(index: int, skill: Skill) -> None:
        async with limiter:
            try:
                versions[index] = await client.beta.skills.versions.retrieve(
                    skill.version, skill_id=skill.skill_id
                )
            except Exception as e:
                log.warning("failed to download skill skill_id=%s: %s", skill.skill_id, e)

    async with anyio.create_task_group() as group:
        for index, skill in enumerate(skills):
            group.start_soon(fetch_version, index, skill)

    # Download the first skill of each name concurrently; only fall back to later
    # duplicates if the earlier one fails to download or extract.
    seen_names: set[str] = set()
    primary_indices: list[int] = []
    for index, version in enumerate(versions):
        if version is not None and version.name not in seen_names:
            seen_names.add(version.name)
            primary_indices.append(index)

    archives: dict[int, bytes] = {}

    async def fetch_archive(index: int, skill: Skill, version: BetaSkillVersion) -> None:
        async with limiter:
            try:
                # `skill.version` may be the alias `"latest"`, which only the
                # retrieve endpoint resolves; download by the concrete id it returned.
                response = await client.beta.skills.versions.download(version.id, skill_id=skill.skill_id)
                archives[index] = await response.read()
            except Exception as e:
                log.warning("failed to download skill skill_id=%s: %s", skill.skill_id, e)

    async with anyio.create_task_group() as group:
        for index in primary_indices:
            version = versions[index]
            assert version is not None
            group.start_soon(fetch_archive, index, skills[index], version)

    downloaded: list[Path] = []
    for index, (skill, version) in enumerate(zip(skills, versions)):
        if version is None:
            continue
        try:
            if any(version.name == dest.name for dest in downloaded):
                log.warning("an earlier skill has the name %r; skipping skill_id=%s", version.name, skill.skill_id)
                continue
            if index in archives:
                archive = archives[index]
            elif index in primary_indices:
                # Primary fetch already failed and logged its warning.
                continue
            else:
                response = await client.beta.skills.versions.download(version.id, skill_id=skill.skill_id)
                archive = await response.read()
            dest = await run_sync(install, archive, workdir, version.name)
            downloaded.append(dest)
            log.info("downloaded skill skill_id=%s version=%s -> %s", skill.skill_id, version.id, dest)
        except Exception as e:
            log.warning("failed to download skill skill_id=%s: %s", skill.skill_id, e)
        except BaseException:
            # A cancelled caller never learns which directories to remove.
            with anyio.CancelScope(shield=True):
                await run_sync(remove_skills, workdir, downloaded)
            raise
    return downloaded


def skills_with_subagents(agent: BetaManagedAgentsSessionAgent) -> Iterable[Skill]:
    """The first version of a skill wins."""
    skills = list(agent.skills)
    multiagent = agent.multiagent
    if multiagent is not None and multiagent.type == "coordinator":
        skills += [skill for member in multiagent.agents if member.type == "agent" for skill in member.skills]
    elif multiagent is not None and multiagent.type == "multiagent_20261001":
        for group in (multiagent.subagents, multiagent.workflows):
            if group.type == "enabled":
                skills += [skill for member in group.predefined_agents for skill in member.skills]

    by_id: dict[str, Skill] = {}
    for skill in skills:
        by_id.setdefault(skill.skill_id, skill)
    return by_id.values()


def remove_skills(workdir: str | os.PathLike[str], skill_dirs: Iterable[Path]) -> None:
    # A command can have replaced the directory of the skills with a link that leads out of the workdir.
    root = Root.at(TrustedPath.trust(workdir), replaced_files="owner-only")
    for skill_dir in skill_dirs:
        try:
            root.remove_tree(f"skills/{skill_dir.name}")
        except SecureFSError as e:
            log.warning("failed to remove downloaded skill dir %s: %s", skill_dir, e)


def install(archive: bytes, workdir: str | os.PathLike[str], name: str) -> Path:
    """Replaces nothing until the whole archive is written."""
    trusted = TrustedPath.trust(workdir)
    trusted.child(name)  # Raises if it is not one name.

    with ZipFile(io.BytesIO(archive)) as zip:
        members = [
            (info.filename.replace("\\", "/").removeprefix("./"), info) for info in zip.infolist() if not info.is_dir()
        ]

        if sum(info.file_size for _, info in members) > MAX_UNPACKED_BYTES:
            raise ValueError(f"the skill archive unpacks to more than {MAX_UNPACKED_BYTES} bytes")

        for path, info in members:
            if ".." in path.split("/"):
                raise ValueError(f"the skill archive has an unsafe path: {path!r}")
            # Of any other, `read` inflates more than it is asked for.
            if info.compress_type not in (ZIP_STORED, ZIP_DEFLATED):
                raise ValueError(f"the skill archive has a file that is neither stored nor deflated: {path!r}")

        wrapper = members[0][0].split("/")[0] + "/" if members else ""
        skipped = len(wrapper) if all(path.startswith(wrapper) for path, _ in members) else 0

        def entries() -> Iterator[TreeEntry]:
            yield TreeDir("new")
            for path, info in members:
                with zip.open(info) as member:
                    # `zip.read` could inflate more than `file_size`.
                    content = member.read(info.file_size)
                yield TreeFile(f"new/{path[skipped:]}", bool(info.external_attr >> 16 & 0o111), content)

        skills = Root.ensure(trusted, replaced_files="owner-only").ensure_root("skills")
        work = f".skill-{uuid.uuid4()}"
        staged = skills.write_tree(
            work, entries(), max_entries=MAX_UNPACKED_ENTRIES, max_total_bytes=MAX_UNPACKED_BYTES
        )

    try:
        try:
            skills.rename(name, f"{work}/old")
        except SecureFSError as e:
            # A directory of a container image can be removed, but not renamed.
            if e.errno == "EXDEV":
                skills.remove_tree(name)
            elif e.code != "not-found":
                raise
        skills.rename(f"{work}/new", name)
        return Path(skills.path_for_subprocess(name).value)
    finally:
        with suppress(SecureFSError):
            staged.destroy()
