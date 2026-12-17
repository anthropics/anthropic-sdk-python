from __future__ import annotations

from pathlib import Path

from anthropic.lib.tools._files import LineRangeCollector, read_text_exact, write_text_exact


def test_read_text_exact_keeps_crlf_and_lone_cr(tmp_path: Path) -> None:
    path = tmp_path / "f.txt"
    path.write_bytes(b"a\r\nb\rc\n")
    assert read_text_exact(path) == "a\r\nb\rc\n"
    assert path.read_text(encoding="utf-8") == "a\nb\nc\n"


def test_write_text_exact_writes_verbatim(tmp_path: Path) -> None:
    path = tmp_path / "f.txt"
    write_text_exact(path, "a\r\nb\rc\né")
    assert path.read_bytes() == b"a\r\nb\rc\n\xc3\xa9"


def test_read_range_skips_whole_chunks_before_first_requested_line() -> None:
    class Prefix(bytes):
        def find(self, *_args: object, **_kwargs: object) -> int:
            raise AssertionError("searched individual lines in a chunk entirely before the range")

    lines = LineRangeCollector(file_path="log", start_line=1002, end_line=1003, limit=10)
    lines.collect_from(Prefix(b"skip\n" * 1000 + b"par"))
    lines.collect_from(b"tial\nfi")
    lines.collect_from(b"rst\r\nend\nafter")
    assert lines.text() == "first\r\nend"
    assert lines.range_is_collected()
