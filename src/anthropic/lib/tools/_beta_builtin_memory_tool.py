from __future__ import annotations

from abc import abstractmethod
from typing import TYPE_CHECKING, Any, List, cast
from pathlib import Path
from contextlib import suppress, contextmanager
from collections.abc import Iterator
from typing_extensions import override, assert_never

from anyio import Path as AsyncPath
from anyio.to_thread import run_sync

from anthropic.types.beta import (
    BetaMemoryTool20250818ViewCommand,
    BetaMemoryTool20250818CreateCommand,
    BetaMemoryTool20250818DeleteCommand,
    BetaMemoryTool20250818InsertCommand,
    BetaMemoryTool20250818RenameCommand,
    BetaMemoryTool20250818StrReplaceCommand,
)

from ..._models import construct_type_unchecked
from ..._secure_fs import Root, Stat, Entry, Verdict, TrustedPath, SecureFSError, resolve_trusted
from ...types.beta import (
    BetaMemoryTool20250818Param,
    BetaMemoryTool20250818Command,
    BetaCacheControlEphemeralParam,
    BetaMemoryTool20250818ViewCommand,
    BetaMemoryTool20250818CreateCommand,
    BetaMemoryTool20250818DeleteCommand,
    BetaMemoryTool20250818InsertCommand,
    BetaMemoryTool20250818RenameCommand,
    BetaMemoryTool20250818StrReplaceCommand,
)
from ._beta_functions import (
    ToolError,
    BetaBuiltinFunctionTool,
    BetaFunctionToolResultType,
    BetaAsyncBuiltinFunctionTool,
)

MAX_LINES = 999999
LINE_NUMBER_WIDTH = len(str(MAX_LINES))


class BetaAbstractMemoryTool(BetaBuiltinFunctionTool):
    """Abstract base class for memory tool implementations.

    This class provides the interface for implementing a custom memory backend for Claude.

    Subclass this to create your own memory storage solution (e.g., database, cloud storage, encrypted files, etc.).

    Example usage:

    ```py
    class MyMemoryTool(BetaAbstractMemoryTool):
        def view(self, command: BetaMemoryTool20250818ViewCommand) -> BetaFunctionToolResultType:
            ...
            return "view result"

        def create(self, command: BetaMemoryTool20250818CreateCommand) -> BetaFunctionToolResultType:
            ...
            return "created successfully"

        # ... implement other abstract methods


    client = Anthropic()
    memory_tool = MyMemoryTool()
    message = client.beta.messages.tool_runner(
        model="claude-sonnet-5-5",
        max_tokens=1024,
        messages=[{"role": "user", "content": "Remember that I like coffee"}],
        tools=[memory_tool],
    ).until_done()
    ```
    """

    def __init__(self, *, cache_control: BetaCacheControlEphemeralParam | None = None) -> None:
        super().__init__()
        self._cache_control = cache_control

    @override
    def to_dict(self) -> BetaMemoryTool20250818Param:
        param: BetaMemoryTool20250818Param = {"type": "memory_20250818", "name": "memory"}

        if self._cache_control is not None:
            param["cache_control"] = self._cache_control

        return param

    @override
    def call(self, input: object) -> BetaFunctionToolResultType:
        command = cast(
            BetaMemoryTool20250818Command,
            construct_type_unchecked(value=input, type_=cast(Any, BetaMemoryTool20250818Command)),
        )
        return self.execute(command)

    def execute(self, command: BetaMemoryTool20250818Command) -> BetaFunctionToolResultType:
        """Execute a memory command and return the result.

        This method dispatches to the appropriate handler method based on the
        command type (view, create, str_replace, insert, delete, rename).

        You typically don't need to override this method.
        """
        if command.command == "view":
            return self.view(command)
        elif command.command == "create":
            return self.create(command)
        elif command.command == "str_replace":
            return self.str_replace(command)
        elif command.command == "insert":
            return self.insert(command)
        elif command.command == "delete":
            return self.delete(command)
        elif command.command == "rename":
            return self.rename(command)
        elif TYPE_CHECKING:  # type: ignore[unreachable]
            assert_never(command)
        else:
            raise NotImplementedError(f"Unknown command: {command.command}")

    @abstractmethod
    def view(self, command: BetaMemoryTool20250818ViewCommand) -> BetaFunctionToolResultType:
        """View the contents of a memory path."""
        pass

    @abstractmethod
    def create(self, command: BetaMemoryTool20250818CreateCommand) -> BetaFunctionToolResultType:
        """Create a new memory file with the specified content."""
        pass

    @abstractmethod
    def str_replace(self, command: BetaMemoryTool20250818StrReplaceCommand) -> BetaFunctionToolResultType:
        """Replace text in a memory file."""
        pass

    @abstractmethod
    def insert(self, command: BetaMemoryTool20250818InsertCommand) -> BetaFunctionToolResultType:
        """Insert text at a specific line number in a memory file."""
        pass

    @abstractmethod
    def delete(self, command: BetaMemoryTool20250818DeleteCommand) -> BetaFunctionToolResultType:
        """Delete a memory file or directory."""
        pass

    @abstractmethod
    def rename(self, command: BetaMemoryTool20250818RenameCommand) -> BetaFunctionToolResultType:
        """Rename or move a memory file or directory."""
        pass

    def clear_all_memory(self) -> BetaFunctionToolResultType:
        """Clear all memory data."""
        raise NotImplementedError("clear_all_memory not implemented")


class BetaAsyncAbstractMemoryTool(BetaAsyncBuiltinFunctionTool):
    """Abstract base class for async memory tool implementations.

    This class provides the interface for implementing a custom memory backend for Claude.

    Subclass this to create your own memory storage solution (e.g., database, cloud storage, encrypted files, etc.).

    Example usage:

    ```py
    class MyMemoryTool(BetaAsyncAbstractMemoryTool):
        async def view(self, command: BetaMemoryTool20250818ViewCommand) -> BetaFunctionToolResultType:
            ...
            return "view result"

        async def create(self, command: BetaMemoryTool20250818CreateCommand) -> BetaFunctionToolResultType:
            ...
            return "created successfully"

        # ... implement other abstract methods


    client = AsyncAnthropic()
    memory_tool = MyMemoryTool()
    message = await client.beta.messages.tool_runner(
        model="claude-sonnet-5-5",
        max_tokens=1024,
        messages=[{"role": "user", "content": "Remember that I like coffee"}],
        tools=[memory_tool],
    ).until_done()
    ```
    """

    def __init__(self, *, cache_control: BetaCacheControlEphemeralParam | None = None) -> None:
        super().__init__()
        self._cache_control = cache_control

    @override
    def to_dict(self) -> BetaMemoryTool20250818Param:
        param: BetaMemoryTool20250818Param = {"type": "memory_20250818", "name": "memory"}

        if self._cache_control is not None:
            param["cache_control"] = self._cache_control

        return param

    @override
    async def call(self, input: object) -> BetaFunctionToolResultType:
        command = cast(
            BetaMemoryTool20250818Command,
            construct_type_unchecked(value=input, type_=cast(Any, BetaMemoryTool20250818Command)),
        )
        return await self.execute(command)

    async def execute(self, command: BetaMemoryTool20250818Command) -> BetaFunctionToolResultType:
        """Execute a memory command and return the result.

        This method dispatches to the appropriate handler method based on the
        command type (view, create, str_replace, insert, delete, rename).

        You typically don't need to override this method.
        """
        if command.command == "view":
            return await self.view(command)
        elif command.command == "create":
            return await self.create(command)
        elif command.command == "str_replace":
            return await self.str_replace(command)
        elif command.command == "insert":
            return await self.insert(command)
        elif command.command == "delete":
            return await self.delete(command)
        elif command.command == "rename":
            return await self.rename(command)
        elif TYPE_CHECKING:  # type: ignore[unreachable]
            assert_never(command)
        else:
            raise NotImplementedError(f"Unknown command: {command.command}")

    @abstractmethod
    async def view(self, command: BetaMemoryTool20250818ViewCommand) -> BetaFunctionToolResultType:
        """View the contents of a memory path."""
        pass

    @abstractmethod
    async def create(self, command: BetaMemoryTool20250818CreateCommand) -> BetaFunctionToolResultType:
        """Create a new memory file with the specified content."""
        pass

    @abstractmethod
    async def str_replace(self, command: BetaMemoryTool20250818StrReplaceCommand) -> BetaFunctionToolResultType:
        """Replace text in a memory file."""
        pass

    @abstractmethod
    async def insert(self, command: BetaMemoryTool20250818InsertCommand) -> BetaFunctionToolResultType:
        """Insert text at a specific line number in a memory file."""
        pass

    @abstractmethod
    async def delete(self, command: BetaMemoryTool20250818DeleteCommand) -> BetaFunctionToolResultType:
        """Delete a memory file or directory."""
        pass

    @abstractmethod
    async def rename(self, command: BetaMemoryTool20250818RenameCommand) -> BetaFunctionToolResultType:
        """Rename or move a memory file or directory."""
        pass

    async def clear_all_memory(self) -> BetaFunctionToolResultType:
        """Clear all memory data."""
        raise NotImplementedError("clear_all_memory not implemented")


@contextmanager
def as_tool_error() -> Iterator[None]:
    try:
        yield
    except SecureFSError as e:
        raise ToolError(f"memory: {e}") from e


def path_in_memories(memory_path: str) -> str:
    if not memory_path.startswith("/memories"):
        raise ToolError(f"Path must start with /memories, got: {memory_path}")
    return memory_path[len("/memories") :].lstrip("/")


def _split_lines_keeping_cr(content: str) -> List[str]:
    """Split on LF only (keeping any CR), without the empty tail a trailing newline leaves."""
    lines = content.split("\n")
    if lines[-1] == "":
        lines.pop()
    return lines


def _format_file_size(bytes_size: int) -> str:
    if bytes_size == 0:
        return "0B"
    k = 1024
    sizes = ["B", "K", "M", "G"]
    i = int(bytes_size.bit_length() - 1) // 10
    i = min(i, len(sizes) - 1)
    size = bytes_size / (k**i)

    if size == int(size):
        return f"{int(size)}{sizes[i]}"
    else:
        return f"{size:.1f}{sizes[i]}"


class BetaLocalFilesystemMemoryTool(BetaAbstractMemoryTool):
    """File-based memory storage implementation for Claude conversations"""

    def __init__(self, base_path: str = "./memory"):
        super().__init__()
        self.base_path = Path(base_path)
        self.memory_root = self.base_path / "memories"
        self._root()

    @as_tool_error()
    def _root(self) -> Root:
        return Root.ensure(TrustedPath.trust(self.memory_root), replaced_files="owner-only")

    def _read(self, memory_path: str) -> str:
        content = self._root().read(path_in_memories(memory_path), max_bytes=None)
        if content is None:
            raise ToolError(f"The path {memory_path} does not exist. Please provide a valid path.")
        return content.decode("utf-8")

    def _write(self, memory_path: str, content: str) -> None:
        self._root().write(path_in_memories(memory_path), content, if_exists="replace")

    @override
    @as_tool_error()
    def view(self, command: BetaMemoryTool20250818ViewCommand) -> str:
        root = self._root()
        target = path_in_memories(command.path)
        stat = root.stat(target)

        if stat is not None and stat.kind == "dir":
            lines = [f"{_format_file_size(stat.size)}\t{command.path}"]

            def list_entry(entry: Entry) -> Verdict:
                if entry.path.rpartition("/")[2].startswith("."):
                    return "skip"
                found: Entry | Stat | None = entry
                if entry.kind == "link":
                    with suppress(SecureFSError):
                        found = root.stat(entry.path)
                if found is not None and found.kind in ("file", "dir"):
                    end = "/" if found.kind == "dir" else ""
                    lines.append(f"{_format_file_size(found.size)}\t/memories/{entry.path}{end}")
                return None

            root.walk(target, list_entry, if_unlistable="skip", max_entries=None, max_depth=2)

            header = f"Here're the files and directories up to 2 levels deep in {command.path}, excluding hidden items:"
            return f"{header}\n" + "\n".join(lines)
        else:
            content = self._read(command.path)
            lines = content.split("\n")

            if len(lines) > MAX_LINES:
                raise ToolError(f"File {command.path} exceeds maximum line limit of 999,999 lines.")

            display_lines = lines
            start_num = 1

            if command.view_range and len(command.view_range) == 2:
                start_line = max(1, command.view_range[0]) - 1
                end_line = len(lines) if command.view_range[1] == -1 else command.view_range[1]
                display_lines = lines[start_line:end_line]
                start_num = start_line + 1

            numbered_lines = [
                f"{str(i + start_num).rjust(LINE_NUMBER_WIDTH)}\t{line}" for i, line in enumerate(display_lines)
            ]

            return f"Here's the content of {command.path} with line numbers:\n" + "\n".join(numbered_lines)

    @override
    @as_tool_error()
    def create(self, command: BetaMemoryTool20250818CreateCommand) -> str:
        self._root().write(path_in_memories(command.path), command.file_text, if_exists="refuse")

        return f"File created successfully at: {command.path}"

    @override
    @as_tool_error()
    def str_replace(self, command: BetaMemoryTool20250818StrReplaceCommand) -> str:
        content = self._read(command.path)

        pos = content.find(command.old_str)
        if pos == -1:
            raise ToolError(
                f"No replacement was performed, old_str `{command.old_str}` did not appear verbatim in {command.path}."
            )

        # Start one character later so overlapping matches also count.
        if content.find(command.old_str, pos + 1) != -1:
            matching_lines: List[int] = []
            start = 0
            while True:
                pos = content.find(command.old_str, start)
                if pos == -1:
                    break
                matching_lines.append(content[:pos].count("\n") + 1)
                start = pos + 1
            raise ToolError(
                f"No replacement was performed. Multiple occurrences of old_str `{command.old_str}` in lines: {', '.join(map(str, matching_lines))}. Please ensure it is unique"
            )

        changed_line_index = content[:pos].count("\n")
        new_content = content.replace(command.old_str, command.new_str)
        self._write(command.path, new_content)

        new_lines = new_content.split("\n")
        context_start = max(0, changed_line_index - 2)
        context_end = min(len(new_lines), changed_line_index + 3)
        snippet = [
            f"{str(line_num).rjust(LINE_NUMBER_WIDTH)}\t{new_lines[line_num - 1]}"
            for line_num in range(context_start + 1, context_end + 1)
        ]

        return (
            f"The memory file has been edited. Here is the snippet showing the change (with line numbers):\n"
            + "\n".join(snippet)
        )

    @override
    @as_tool_error()
    def insert(self, command: BetaMemoryTool20250818InsertCommand) -> str:
        content = self._read(command.path)
        lines = _split_lines_keeping_cr(content)

        if command.insert_line < 0 or command.insert_line > len(lines):
            raise ToolError(
                f"Invalid `insert_line` parameter: {command.insert_line}. "
                f"It should be within the range [0, {len(lines)}]."
            )

        lines.insert(command.insert_line, command.insert_text.rstrip("\n"))
        new_content = "\n".join(lines)
        if not new_content.endswith("\n"):
            new_content += "\n"
        self._write(command.path, new_content)
        return f"The file {command.path} has been edited."

    @override
    @as_tool_error()
    def delete(self, command: BetaMemoryTool20250818DeleteCommand) -> str:
        root = self._root()
        target = path_in_memories(command.path)
        try:
            root.remove(target)
        except SecureFSError as e:
            if e.code == "not-found":
                raise ToolError(f"The path {command.path} does not exist") from e
            if e.code != "not-a-file":
                raise
            root.remove_tree(target)

        return f"Successfully deleted {command.path}"

    @override
    @as_tool_error()
    def rename(self, command: BetaMemoryTool20250818RenameCommand) -> str:
        self._root().rename(path_in_memories(command.old_path), path_in_memories(command.new_path))

        return f"Successfully renamed {command.old_path} to {command.new_path}"

    @override
    @as_tool_error()
    def clear_all_memory(self) -> str:
        """Override the base implementation to provide file system clearing."""
        directory = Path(TrustedPath.trust(self.memory_root).value)
        real, real_parent = (Path(resolve_trusted(str(path))[0]) for path in (directory, directory.parent))
        if real != real_parent / directory.name:
            raise ToolError("The memory directory is a link, so it is not cleared.")
        parent = Root.ensure(TrustedPath.trust(directory.parent), replaced_files="owner-only")
        parent.remove_tree(directory.name)
        parent.ensure_root(directory.name)
        return "All memory cleared"


class BetaAsyncLocalFilesystemMemoryTool(BetaAsyncAbstractMemoryTool):
    """Async file-based memory storage implementation for Claude conversations"""

    def __init__(self, base_path: str = "./memory"):
        super().__init__()
        self.base_path = AsyncPath(base_path)
        self.memory_root = self.base_path / "memories"

    async def _sync_tool(self) -> BetaLocalFilesystemMemoryTool:
        # It creates the directory, so it is not made in `__init__`.
        return await run_sync(BetaLocalFilesystemMemoryTool, str(self.base_path))

    @override
    async def view(self, command: BetaMemoryTool20250818ViewCommand) -> str:
        return await run_sync((await self._sync_tool()).view, command)

    @override
    async def create(self, command: BetaMemoryTool20250818CreateCommand) -> str:
        return await run_sync((await self._sync_tool()).create, command)

    @override
    async def str_replace(self, command: BetaMemoryTool20250818StrReplaceCommand) -> str:
        return await run_sync((await self._sync_tool()).str_replace, command)

    @override
    async def insert(self, command: BetaMemoryTool20250818InsertCommand) -> str:
        return await run_sync((await self._sync_tool()).insert, command)

    @override
    async def delete(self, command: BetaMemoryTool20250818DeleteCommand) -> str:
        return await run_sync((await self._sync_tool()).delete, command)

    @override
    async def rename(self, command: BetaMemoryTool20250818RenameCommand) -> str:
        return await run_sync((await self._sync_tool()).rename, command)

    @override
    async def clear_all_memory(self) -> str:
        """Override the base implementation to provide file system clearing."""
        return await run_sync((await self._sync_tool()).clear_all_memory)
