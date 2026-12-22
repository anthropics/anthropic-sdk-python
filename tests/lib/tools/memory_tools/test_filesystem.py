from __future__ import annotations

import os
import tempfile
from typing import Iterator
from pathlib import Path

import pytest

from anthropic.types.beta import (
    BetaMemoryTool20250818ViewCommand,
    BetaMemoryTool20250818CreateCommand,
    BetaMemoryTool20250818DeleteCommand,
    BetaMemoryTool20250818InsertCommand,
    BetaMemoryTool20250818RenameCommand,
    BetaMemoryTool20250818StrReplaceCommand,
)
from anthropic.lib.tools._beta_functions import ToolError
from anthropic.lib.tools._beta_builtin_memory_tool import (
    BetaLocalFilesystemMemoryTool,
    BetaAsyncLocalFilesystemMemoryTool,
)


@pytest.fixture
def temp_directory() -> Iterator[str]:
    with tempfile.TemporaryDirectory() as tmpdirname:
        yield tmpdirname


@pytest.fixture
def sync_local_filesystem_tool(temp_directory: str) -> BetaLocalFilesystemMemoryTool:
    return BetaLocalFilesystemMemoryTool(base_path=temp_directory)


@pytest.fixture
def async_local_filesystem_tool(temp_directory: str) -> BetaAsyncLocalFilesystemMemoryTool:
    return BetaAsyncLocalFilesystemMemoryTool(base_path=temp_directory)


def get_directory_snapshot(base_path: str) -> dict[str, str]:
    """Get a snapshot of directory contents with relative paths."""
    snapshot: dict[str, str] = {}
    for root, _, files in os.walk(base_path):
        for file in files:
            full_path = os.path.join(root, file)
            rel_path = os.path.relpath(full_path, base_path)
            with open(full_path, "r") as f:
                snapshot[rel_path] = f.read()
    return snapshot


class TestBetaLocalFilesystemMemoryTool:
    def test_error_when_the_directory_cannot_be_created(self, temp_directory: str) -> None:
        Path(temp_directory, "memories").write_text("a file")

        with pytest.raises(ToolError, match="memory: not a directory"):
            BetaLocalFilesystemMemoryTool(base_path=temp_directory)

    def test_create(self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool) -> None:
        result = sync_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create",
                file_text="Hello, World!",
                path="/memories/test_file.txt",
            )
        )
        assert result == "File created successfully at: /memories/test_file.txt"
        dir_snapshot = get_directory_snapshot(str(sync_local_filesystem_tool.base_path))
        assert dir_snapshot == {"memories/test_file.txt": "Hello, World!"}

    def test_create_error_if_file_already_exists(
        self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool
    ) -> None:
        sync_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create",
                file_text="Original",
                path="/memories/existing.txt",
            )
        )

        with pytest.raises(ToolError, match='memory: already exists: "existing.txt"'):
            sync_local_filesystem_tool.create(
                BetaMemoryTool20250818CreateCommand(
                    command="create",
                    file_text="New",
                    path="/memories/existing.txt",
                )
            )

    def test_view_file(self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool) -> None:
        sync_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create",
                file_text="Line 1\nLine 2\nLine 3",
                path="/memories/view_test.txt",
            )
        )

        result = sync_local_filesystem_tool.view(
            BetaMemoryTool20250818ViewCommand(command="view", path="/memories/view_test.txt")
        )
        assert (
            result
            == "Here's the content of /memories/view_test.txt with line numbers:\n     1\tLine 1\n     2\tLine 2\n     3\tLine 3"
        )

    def test_view_directory(self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool) -> None:
        sync_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create",
                file_text="File 1",
                path="/memories/dir/file1.txt",
            )
        )

        sync_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create",
                file_text="File 2",
                path="/memories/dir/file2.txt",
            )
        )

        result = sync_local_filesystem_tool.view(
            BetaMemoryTool20250818ViewCommand(command="view", path="/memories/dir")
        )

        assert "Here're the files and directories up to 2 levels deep in /memories/dir" in result
        assert "/memories/dir" in result
        assert "/memories/dir/file1.txt" in result
        assert "/memories/dir/file2.txt" in result

    def test_view_file_with_range(self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool) -> None:
        sync_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create",
                file_text="Line 1\nLine 2\nLine 3\nLine 4\nLine 5",
                path="/memories/range_test.txt",
            )
        )

        result = sync_local_filesystem_tool.view(
            BetaMemoryTool20250818ViewCommand(command="view", path="/memories/range_test.txt", view_range=[2, 4])
        )

        assert (
            result
            == "Here's the content of /memories/range_test.txt with line numbers:\n     2\tLine 2\n     3\tLine 3\n     4\tLine 4"
        )

    def test_view_error_for_non_existent_file(self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool) -> None:
        with pytest.raises(
            ToolError, match="The path /memories/nonexistent.txt does not exist. Please provide a valid path."
        ):
            sync_local_filesystem_tool.view(
                BetaMemoryTool20250818ViewCommand(command="view", path="/memories/nonexistent.txt")
            )

    def test_view_error_for_files_with_too_many_lines(
        self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool
    ) -> None:
        too_many_lines = "\n".join(["line"] * 1000000)
        sync_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create",
                file_text=too_many_lines,
                path="/memories/huge.txt",
            )
        )

        with pytest.raises(ToolError, match=r"exceeds maximum line limit of 999,999 lines"):
            sync_local_filesystem_tool.view(
                BetaMemoryTool20250818ViewCommand(command="view", path="/memories/huge.txt")
            )

    def test_str_replace(self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool) -> None:
        sync_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create",
                file_text="Line 1\nOld Text\nLine 3",
                path="/memories/replace_test.txt",
            )
        )

        result = sync_local_filesystem_tool.str_replace(
            BetaMemoryTool20250818StrReplaceCommand(
                command="str_replace",
                path="/memories/replace_test.txt",
                old_str="Old Text",
                new_str="New Text",
            )
        )

        assert (
            result
            == "The memory file has been edited. Here is the snippet showing the change (with line numbers):\n     1\tLine 1\n     2\tNew Text\n     3\tLine 3"
        )

        dir_snapshot = get_directory_snapshot(str(sync_local_filesystem_tool.base_path))
        assert dir_snapshot == {"memories/replace_test.txt": "Line 1\nNew Text\nLine 3"}

    def test_str_replace_error_when_string_not_found(
        self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool
    ) -> None:
        sync_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create",
                file_text="Hello, World!",
                path="/memories/replace_test.txt",
            )
        )

        with pytest.raises(
            ToolError,
            match="No replacement was performed, old_str `NotFound` did not appear verbatim in /memories/replace_test.txt.",
        ):
            sync_local_filesystem_tool.str_replace(
                BetaMemoryTool20250818StrReplaceCommand(
                    command="str_replace",
                    path="/memories/replace_test.txt",
                    old_str="NotFound",
                    new_str="Python",
                )
            )

    def test_str_replace_error_when_string_appears_multiple_times(
        self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool
    ) -> None:
        sync_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create",
                file_text="Hello\nMiddle\nHello",
                path="/memories/replace_test.txt",
            )
        )

        with pytest.raises(
            ToolError,
            match=r"No replacement was performed\. Multiple occurrences of old_str `Hello` in lines: 1, 3\. Please ensure it is unique",
        ):
            sync_local_filesystem_tool.str_replace(
                BetaMemoryTool20250818StrReplaceCommand(
                    command="str_replace",
                    path="/memories/replace_test.txt",
                    old_str="Hello",
                    new_str="Hi",
                )
            )

    def test_str_replace_rejects_overlapping_matches(
        self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool
    ) -> None:
        path = sync_local_filesystem_tool.memory_root / "overlap.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"A\nA\nA")

        with pytest.raises(ToolError, match="in lines: 1, 2"):
            sync_local_filesystem_tool.str_replace(
                BetaMemoryTool20250818StrReplaceCommand(
                    command="str_replace", path="/memories/overlap.txt", old_str="A\nA", new_str="B"
                )
            )
        assert path.read_bytes() == b"A\nA\nA"

    def test_str_replace_error_for_non_existent_file(
        self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool
    ) -> None:
        with pytest.raises(
            ToolError, match="The path /memories/nonexistent.txt does not exist. Please provide a valid path."
        ):
            sync_local_filesystem_tool.str_replace(
                BetaMemoryTool20250818StrReplaceCommand(
                    command="str_replace",
                    path="/memories/nonexistent.txt",
                    old_str="old",
                    new_str="new",
                )
            )

    def test_insert(self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool) -> None:
        sync_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create", file_text="Line 1\nLine 2", path="/memories/insert_test.txt"
            )
        )

        result = sync_local_filesystem_tool.insert(
            BetaMemoryTool20250818InsertCommand(
                command="insert", path="/memories/insert_test.txt", insert_line=1, insert_text="Inserted Line"
            )
        )
        assert result == "The file /memories/insert_test.txt has been edited."

        dir_snapshot = get_directory_snapshot(str(sync_local_filesystem_tool.base_path))
        assert dir_snapshot == {"memories/insert_test.txt": "Line 1\nInserted Line\nLine 2\n"}

    def test_insert_at_beginning_of_file(self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool) -> None:
        sync_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create", file_text="Line 1\nLine 2", path="/memories/insert_test.txt"
            )
        )

        sync_local_filesystem_tool.insert(
            BetaMemoryTool20250818InsertCommand(
                command="insert", path="/memories/insert_test.txt", insert_line=0, insert_text="First Line"
            )
        )

        dir_snapshot = get_directory_snapshot(str(sync_local_filesystem_tool.base_path))
        assert dir_snapshot == {"memories/insert_test.txt": "First Line\nLine 1\nLine 2\n"}

    def test_insert_at_end_of_file(self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool) -> None:
        sync_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create", file_text="Line 1\nLine 2", path="/memories/insert_test.txt"
            )
        )

        sync_local_filesystem_tool.insert(
            BetaMemoryTool20250818InsertCommand(
                command="insert", path="/memories/insert_test.txt", insert_line=2, insert_text="Last Line"
            )
        )

        dir_snapshot = get_directory_snapshot(str(sync_local_filesystem_tool.base_path))
        assert dir_snapshot == {"memories/insert_test.txt": "Line 1\nLine 2\nLast Line\n"}

    def test_view_preserves_crlf_line_endings(self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool) -> None:
        (sync_local_filesystem_tool.memory_root / "crlf.txt").write_bytes(b"line1\r\nline2\r\nline3\r\n")

        result = sync_local_filesystem_tool.view(
            BetaMemoryTool20250818ViewCommand(command="view", path="/memories/crlf.txt")
        )
        assert (
            result
            == "Here's the content of /memories/crlf.txt with line numbers:\n     1\tline1\r\n     2\tline2\r\n     3\tline3\r\n     4\t"
        )

    def test_str_replace_preserves_crlf_line_endings(
        self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool
    ) -> None:
        path = sync_local_filesystem_tool.memory_root / "crlf.txt"
        path.write_bytes(b"line1\r\nline2\r\nline3\r\n")

        sync_local_filesystem_tool.str_replace(
            BetaMemoryTool20250818StrReplaceCommand(
                command="str_replace", path="/memories/crlf.txt", old_str="line2", new_str="LINE2"
            )
        )
        assert path.read_bytes() == b"line1\r\nLINE2\r\nline3\r\n"

    def test_insert_preserves_crlf_line_endings(
        self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool
    ) -> None:
        path = sync_local_filesystem_tool.memory_root / "crlf.txt"
        path.write_bytes(b"line1\r\nline2\r\nline3\r\n")

        sync_local_filesystem_tool.insert(
            BetaMemoryTool20250818InsertCommand(
                command="insert", path="/memories/crlf.txt", insert_line=1, insert_text="Inserted"
            )
        )
        assert path.read_bytes() == b"line1\r\nInserted\nline2\r\nline3\r\n"

    def test_insert_error_for_non_existent_file(
        self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool
    ) -> None:
        with pytest.raises(
            ToolError, match="The path /memories/nonexistent.txt does not exist. Please provide a valid path."
        ):
            sync_local_filesystem_tool.insert(
                BetaMemoryTool20250818InsertCommand(
                    command="insert", path="/memories/nonexistent.txt", insert_line=0, insert_text="text"
                )
            )

    def test_insert_error_for_invalid_insert_line(
        self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool
    ) -> None:
        sync_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create", file_text="Line 1\nLine 2", path="/memories/insert_test.txt"
            )
        )

        with pytest.raises(
            ToolError,
            match=r"Invalid `insert_line` parameter: 10. It should be within the range \[0, 2\]",
        ):
            sync_local_filesystem_tool.insert(
                BetaMemoryTool20250818InsertCommand(
                    command="insert", path="/memories/insert_test.txt", insert_line=10, insert_text="text"
                )
            )

    def test_delete(self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool) -> None:
        sync_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create", file_text="To be deleted", path="/memories/delete_me.txt"
            )
        )

        result = sync_local_filesystem_tool.delete(
            BetaMemoryTool20250818DeleteCommand(command="delete", path="/memories/delete_me.txt")
        )
        assert result == "Successfully deleted /memories/delete_me.txt"

        dir_snapshot = get_directory_snapshot(str(sync_local_filesystem_tool.base_path))
        assert dir_snapshot == {}

    def test_delete_directory(self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool) -> None:
        sync_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(command="create", file_text="Content", path="/memories/subdir/file.txt")
        )

        result = sync_local_filesystem_tool.delete(
            BetaMemoryTool20250818DeleteCommand(command="delete", path="/memories/subdir")
        )
        assert result == "Successfully deleted /memories/subdir"

        dir_snapshot = get_directory_snapshot(str(sync_local_filesystem_tool.base_path))
        assert dir_snapshot == {}

    def test_delete_error_when_file_not_found(self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool) -> None:
        with pytest.raises(ToolError, match="The path /memories/nonexistent.txt does not exist"):
            sync_local_filesystem_tool.delete(
                BetaMemoryTool20250818DeleteCommand(command="delete", path="/memories/nonexistent.txt")
            )

    def test_delete_removes_a_link_not_what_it_leads_to(
        self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool
    ) -> None:
        outside = sync_local_filesystem_tool.base_path / "outside.txt"
        outside.write_text("kept")
        (sync_local_filesystem_tool.memory_root / "link").symlink_to("../outside.txt")

        sync_local_filesystem_tool.delete(BetaMemoryTool20250818DeleteCommand(command="delete", path="/memories/link"))

        assert list(sync_local_filesystem_tool.memory_root.iterdir()) == []
        assert outside.read_text() == "kept"

    def test_delete_not_allow_deleting_memories_directory(
        self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool
    ) -> None:
        with pytest.raises(ToolError, match="memory: not a path"):
            sync_local_filesystem_tool.delete(BetaMemoryTool20250818DeleteCommand(command="delete", path="/memories"))

        assert sync_local_filesystem_tool.memory_root.is_dir()

    @pytest.mark.skipif(os.name != "posix", reason="POSIX mode bits only")
    def test_edited_file_is_private_to_its_owner(
        self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool
    ) -> None:
        path = sync_local_filesystem_tool.memory_root / "shared.txt"
        path.write_text("old")
        path.chmod(0o644)

        sync_local_filesystem_tool.str_replace(
            BetaMemoryTool20250818StrReplaceCommand(
                command="str_replace", path="/memories/shared.txt", old_str="old", new_str="new"
            )
        )

        assert path.stat().st_mode & 0o777 == 0o600

    def test_clear_all_memory(self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool) -> None:
        (sync_local_filesystem_tool.memory_root / "dir").mkdir()
        (sync_local_filesystem_tool.memory_root / "dir" / "a.txt").write_text("note")
        (sync_local_filesystem_tool.memory_root / "notes\n.txt").write_text("note")

        assert sync_local_filesystem_tool.clear_all_memory() == "All memory cleared"

        assert list(sync_local_filesystem_tool.memory_root.iterdir()) == []

    def test_clear_all_memory_refuses_a_link(self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool) -> None:
        memory_root = sync_local_filesystem_tool.memory_root
        (memory_root / "notes.txt").write_text("note")
        target = memory_root.rename(memory_root.with_name("target"))
        memory_root.symlink_to(target)

        with pytest.raises(ToolError, match="is a link"):
            sync_local_filesystem_tool.clear_all_memory()

        assert (target / "notes.txt").read_text() == "note"
        assert memory_root.is_symlink()

    def test_rename(self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool) -> None:
        sync_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create", file_text="Original content", path="/memories/old_name.txt"
            )
        )

        result = sync_local_filesystem_tool.rename(
            BetaMemoryTool20250818RenameCommand(
                command="rename", old_path="/memories/old_name.txt", new_path="/memories/new_name.txt"
            )
        )
        assert result == "Successfully renamed /memories/old_name.txt to /memories/new_name.txt"

        dir_snapshot = get_directory_snapshot(str(sync_local_filesystem_tool.base_path))
        assert dir_snapshot == {"memories/new_name.txt": "Original content"}

    def test_path_validation_reject_paths_not_starting_with_memories(
        self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool
    ) -> None:
        with pytest.raises(ToolError, match="Path must start with /memories"):
            sync_local_filesystem_tool.create(
                BetaMemoryTool20250818CreateCommand(command="create", file_text="Invalid", path="/invalid/path.txt")
            )

    def test_symlink_validation_reject_symlink_pointing_outside_memories(
        self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool
    ) -> None:
        with tempfile.TemporaryDirectory() as outside_dir:
            Path(outside_dir, "secret.txt").write_text("sensitive data", encoding="utf-8")

            memories_path = sync_local_filesystem_tool.memory_root
            symlink_path = memories_path / "escape_link"

            os.symlink(outside_dir, symlink_path, target_is_directory=True)

            with pytest.raises(ToolError, match='memory: path leads outside the root: "escape_link/secret.txt"'):
                sync_local_filesystem_tool.view(
                    BetaMemoryTool20250818ViewCommand(command="view", path="/memories/escape_link/secret.txt")
                )

    def test_view_lists_symlinks_only_when_they_stay_inside_memories(
        self, sync_local_filesystem_tool: BetaLocalFilesystemMemoryTool
    ) -> None:
        with tempfile.TemporaryDirectory() as outside_dir:
            secret_path = Path(outside_dir, "secret.txt")
            secret_path.write_text("sensitive data", encoding="utf-8")

            memories_path = sync_local_filesystem_tool.memory_root
            sub_path = memories_path / "sub"
            sub_path.mkdir()
            (sub_path / "notes.txt").write_text("hello", encoding="utf-8")
            os.symlink(Path("sub", "notes.txt"), memories_path / "inside_file")
            os.symlink(outside_dir, memories_path / "outside_dir", target_is_directory=True)
            os.symlink(secret_path, memories_path / "outside_file")
            os.symlink(outside_dir, sub_path / "nested_outside_dir", target_is_directory=True)

            result = sync_local_filesystem_tool.view(
                BetaMemoryTool20250818ViewCommand(command="view", path="/memories")
            )

            assert [line.split("\t")[1] for line in result.splitlines()[2:]] == [
                "/memories/inside_file",
                "/memories/sub/",
                "/memories/sub/notes.txt",
            ]


class TestBetaAsyncLocalFilesystemMemoryTool:
    async def test_error_when_the_directory_cannot_be_created(self, temp_directory: str) -> None:
        Path(temp_directory, "memories").write_text("a file")

        with pytest.raises(ToolError, match="memory: not a directory"):
            await BetaAsyncLocalFilesystemMemoryTool(base_path=temp_directory).clear_all_memory()

    async def test_create(self, async_local_filesystem_tool: BetaAsyncLocalFilesystemMemoryTool) -> None:
        result = await async_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create",
                file_text="Hello, World!",
                path="/memories/test_file.txt",
            )
        )
        assert result == "File created successfully at: /memories/test_file.txt"
        dir_snapshot = get_directory_snapshot(str(async_local_filesystem_tool.base_path))
        assert dir_snapshot == {"memories/test_file.txt": "Hello, World!"}

    async def test_view_file(self, async_local_filesystem_tool: BetaAsyncLocalFilesystemMemoryTool) -> None:
        await async_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create",
                file_text="Line 1\nLine 2\nLine 3",
                path="/memories/view_test.txt",
            )
        )

        result = await async_local_filesystem_tool.view(
            BetaMemoryTool20250818ViewCommand(command="view", path="/memories/view_test.txt")
        )
        assert (
            result
            == "Here's the content of /memories/view_test.txt with line numbers:\n     1\tLine 1\n     2\tLine 2\n     3\tLine 3"
        )

    async def test_str_replace(self, async_local_filesystem_tool: BetaAsyncLocalFilesystemMemoryTool) -> None:
        await async_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create",
                file_text="Line 1\nOld Text\nLine 3",
                path="/memories/replace_test.txt",
            )
        )

        result = await async_local_filesystem_tool.str_replace(
            BetaMemoryTool20250818StrReplaceCommand(
                command="str_replace",
                path="/memories/replace_test.txt",
                old_str="Old Text",
                new_str="New Text",
            )
        )

        assert (
            result
            == "The memory file has been edited. Here is the snippet showing the change (with line numbers):\n     1\tLine 1\n     2\tNew Text\n     3\tLine 3"
        )

        dir_snapshot = get_directory_snapshot(str(async_local_filesystem_tool.base_path))
        assert dir_snapshot == {"memories/replace_test.txt": "Line 1\nNew Text\nLine 3"}

    async def test_str_replace_rejects_overlapping_matches(
        self, async_local_filesystem_tool: BetaAsyncLocalFilesystemMemoryTool
    ) -> None:
        path = Path(str(async_local_filesystem_tool.memory_root)) / "overlap.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"A\nA\nA")

        with pytest.raises(ToolError, match="in lines: 1, 2"):
            await async_local_filesystem_tool.str_replace(
                BetaMemoryTool20250818StrReplaceCommand(
                    command="str_replace", path="/memories/overlap.txt", old_str="A\nA", new_str="B"
                )
            )
        assert path.read_bytes() == b"A\nA\nA"

    async def test_insert(self, async_local_filesystem_tool: BetaAsyncLocalFilesystemMemoryTool) -> None:
        await async_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create", file_text="Line 1\nLine 2", path="/memories/insert_test.txt"
            )
        )

        result = await async_local_filesystem_tool.insert(
            BetaMemoryTool20250818InsertCommand(
                command="insert", path="/memories/insert_test.txt", insert_line=1, insert_text="Inserted Line"
            )
        )
        assert result == "The file /memories/insert_test.txt has been edited."

        dir_snapshot = get_directory_snapshot(str(async_local_filesystem_tool.base_path))
        assert dir_snapshot == {"memories/insert_test.txt": "Line 1\nInserted Line\nLine 2\n"}

    async def test_delete(self, async_local_filesystem_tool: BetaAsyncLocalFilesystemMemoryTool) -> None:
        await async_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create", file_text="To be deleted", path="/memories/delete_me.txt"
            )
        )

        result = await async_local_filesystem_tool.delete(
            BetaMemoryTool20250818DeleteCommand(command="delete", path="/memories/delete_me.txt")
        )
        assert result == "Successfully deleted /memories/delete_me.txt"

        dir_snapshot = get_directory_snapshot(str(async_local_filesystem_tool.base_path))
        assert dir_snapshot == {}

    async def test_rename(self, async_local_filesystem_tool: BetaAsyncLocalFilesystemMemoryTool) -> None:
        await async_local_filesystem_tool.create(
            BetaMemoryTool20250818CreateCommand(
                command="create", file_text="Original content", path="/memories/old_name.txt"
            )
        )

        result = await async_local_filesystem_tool.rename(
            BetaMemoryTool20250818RenameCommand(
                command="rename", old_path="/memories/old_name.txt", new_path="/memories/new_name.txt"
            )
        )
        assert result == "Successfully renamed /memories/old_name.txt to /memories/new_name.txt"

        dir_snapshot = get_directory_snapshot(str(async_local_filesystem_tool.base_path))
        assert dir_snapshot == {"memories/new_name.txt": "Original content"}

    async def test_symlink_validation_reject_symlink_pointing_outside_memories(
        self, async_local_filesystem_tool: BetaAsyncLocalFilesystemMemoryTool
    ) -> None:
        with tempfile.TemporaryDirectory() as outside_dir:
            Path(outside_dir, "secret.txt").write_text("sensitive data", encoding="utf-8")

            memories_path = Path(str(async_local_filesystem_tool.memory_root))
            memories_path.mkdir(parents=True, exist_ok=True)
            symlink_path = memories_path / "escape_link"

            os.symlink(outside_dir, symlink_path, target_is_directory=True)

            with pytest.raises(ToolError, match='memory: path leads outside the root: "escape_link/secret.txt"'):
                await async_local_filesystem_tool.view(
                    BetaMemoryTool20250818ViewCommand(command="view", path="/memories/escape_link/secret.txt")
                )
