from __future__ import annotations

from typing_extensions import override

from anthropic.lib.tools._files import LineRangeCollector


def test_read_range_skips_whole_chunks_before_first_requested_line() -> None:
    class Prefix(bytes):
        @override
        def find(self, *_args: object, **_kwargs: object) -> int:
            raise AssertionError("searched individual lines in a chunk entirely before the range")

    lines = LineRangeCollector(file_path="log", start_line=1002, end_line=1003, limit=10)
    lines.collect_from(Prefix(b"skip\n" * 1000 + b"par"))
    lines.collect_from(b"tial\nfi")
    lines.collect_from(b"rst\r\nend\nafter")
    assert lines.text() == "first\r\nend"
    assert lines.range_is_collected()
