from __future__ import annotations

import io
import re
import inspect
import threading
from typing import Any, Iterable, Iterator
from contextlib import contextmanager
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from typing_extensions import TypeAlias, override

import rich
import pytest
import pydantic
import rich.pretty
import rich.console

ReprArgs: TypeAlias = "Iterable[tuple[str | None, Any]]"


def print_obj(obj: object) -> str:
    """Pretty print an object to a string"""

    # monkeypatch pydantic model printing so that model fields
    # are always printed in the same order so we can reliably
    # use this for snapshot tests
    original_repr = pydantic.BaseModel.__repr_args__

    def __repr_args__(self: pydantic.BaseModel) -> ReprArgs:
        return sorted(original_repr(self), key=lambda arg: arg[0] or arg)

    def __repr_name__(self: pydantic.BaseModel) -> str:
        # Drop generic parameters from the name
        # e.g. `GenericModel[Location]` -> `GenericModel`
        return self.__class__.__name__.split("[", maxsplit=1)[0]

    with pytest.MonkeyPatch.context() as m:
        m.setattr(pydantic.BaseModel, "__repr_args__", __repr_args__)
        m.setattr(pydantic.BaseModel, "__repr_name__", __repr_name__)

        string = rich_print_str(obj)

        # we remove all `fn_name.<locals>.` occurrences
        # so that we can share the same snapshots between
        # pydantic v1 and pydantic v2 as their output for
        # generic models differs, e.g.
        #
        # v2: `GenericModel[test_generic_model.<locals>.Location]`
        # v1: `GenericModel[Location]`
        return clear_locals(string, stacklevel=2)


def get_caller_name(*, stacklevel: int = 1) -> str:
    frame = inspect.currentframe()
    assert frame is not None

    for i in range(stacklevel):
        frame = frame.f_back
        assert frame is not None, f"no {i}th frame"

    return frame.f_code.co_name


def clear_locals(string: str, *, stacklevel: int) -> str:
    caller = get_caller_name(stacklevel=stacklevel + 1)
    return string.replace(f"{caller}.<locals>.", "")


def rich_print_str(obj: object) -> str:
    """Like `rich.print()` but returns the string instead"""

    buf = io.StringIO()
    console = rich.console.Console(
        file=buf,
        width=120,
        force_terminal=False,
        color_system=None,
        record=True,
    )

    # Use Rich's pretty printer for nice multi-line formatting
    rich.pretty.install(console)
    console.print(obj, overflow="fold", width=120)

    result = buf.getvalue()
    # Strip out [~...] patterns to exclude generic content from snapshots
    result = re.sub(r"\[~[^\]]*\]", "", result)
    result = result.replace("[TypeVar]", "")
    return result


LOST_CONNECTION_ANSWERS = [
    pytest.param(b"", id="no_response"),
    pytest.param(b"HTTP/1.1 200 OK\r\nContent-Length: 100\r\n\r\n{", id="cut_off_body"),
]


def low_retry_timeout(*_args: Any, **_kwargs: Any) -> float:
    return 0.001


@contextmanager
def server_that_answers(answer: bytes) -> Iterator[tuple[str, list[str]]]:
    """A local server that writes `answer` for each request and then closes the connection.

    Yields its URL and the paths of the requests that it got so far.
    """
    paths: list[str] = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            paths.append(self.path)
            self.wfile.write(answer)
            self.close_connection = True

        do_POST = do_GET

        @override
        def log_message(self, format: str, *args: object) -> None:
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", paths
        finally:
            server.shutdown()
