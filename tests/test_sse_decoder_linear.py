from __future__ import annotations

import time
from typing import Iterator, AsyncIterator

import pytest

from anthropic._streaming import SSEDecoder

CHUNK_COUNT = 4096
CHUNK_SIZE = 1024
LINEAR_TIME_BUDGET_SECONDS = 0.10


def _make_large_sse_chunks(chunk_count: int = CHUNK_COUNT, chunk_size: int = CHUNK_SIZE) -> list[bytes]:
    """Build a single ~4 MB SSE event split into many 1 KB chunks ending with \\n\\n."""
    payload_chunk = b"a" * (chunk_size - 1) + b"\n"
    chunks = [b"data: " + payload_chunk]
    chunks.extend(payload_chunk for _ in range(chunk_count - 1))
    chunks.append(b"\n")
    return chunks


async def _aiter_from_list(items: list[bytes]) -> AsyncIterator[bytes]:
    for item in items:
        yield item


@pytest.mark.parametrize(
    ("raw_chunks", "expected"),
    [
        pytest.param(
            [b"event: message\n", b"data: hello\n", b"\n"],
            [b"event: message\ndata: hello\n\n"],
            id="lf-lf",
        ),
        pytest.param(
            [b"event: message\r\n", b"data: hello\r\n", b"\r\n"],
            [b"event: message\r\ndata: hello\r\n\r\n"],
            id="crlf-crlf",
        ),
        pytest.param(
            [b"event: message\r", b"data: hello\r", b"\r"],
            [b"event: message\rdata: hello\r\r"],
            id="cr-cr",
        ),
        pytest.param(
            [b"data: first\n\n", b"data: second\r\n\r\n", b"data: trailing"],
            [b"data: first\n\n", b"data: second\r\n\r\n", b"data: trailing"],
            id="mixed-delimiters-and-trailing-partial",
        ),
        pytest.param(
            [b"data: part1", b"-part2", b"\n", b"\n", b"data: tail"],
            [b"data: part1-part2\n\n", b"data: tail"],
            id="split-across-chunks-with-trailing",
        ),
    ],
)
def test_iter_chunks_correctness(raw_chunks: list[bytes], expected: list[bytes]) -> None:
    decoder = SSEDecoder()

    def gen() -> Iterator[bytes]:
        yield from raw_chunks

    result = list(decoder._iter_chunks(gen()))
    assert result == expected
    assert all(type(item) is bytes for item in result)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("raw_chunks", "expected"),
    [
        pytest.param(
            [b"event: message\n", b"data: hello\n", b"\n"],
            [b"event: message\ndata: hello\n\n"],
            id="lf-lf",
        ),
        pytest.param(
            [b"event: message\r\n", b"data: hello\r\n", b"\r\n"],
            [b"event: message\r\ndata: hello\r\n\r\n"],
            id="crlf-crlf",
        ),
        pytest.param(
            [b"event: message\r", b"data: hello\r", b"\r"],
            [b"event: message\rdata: hello\r\r"],
            id="cr-cr",
        ),
        pytest.param(
            [b"data: first\n\n", b"data: second\r\n\r\n", b"data: trailing"],
            [b"data: first\n\n", b"data: second\r\n\r\n", b"data: trailing"],
            id="mixed-delimiters-and-trailing-partial",
        ),
        pytest.param(
            [b"data: part1", b"-part2", b"\n", b"\n", b"data: tail"],
            [b"data: part1-part2\n\n", b"data: tail"],
            id="split-across-chunks-with-trailing",
        ),
    ],
)
async def test_aiter_chunks_correctness(raw_chunks: list[bytes], expected: list[bytes]) -> None:
    decoder = SSEDecoder()
    result = [chunk async for chunk in decoder._aiter_chunks(_aiter_from_list(raw_chunks))]
    assert result == expected
    assert all(type(item) is bytes for item in result)


def test_iter_chunks_linear_time_large_event() -> None:
    decoder = SSEDecoder()
    chunks = _make_large_sse_chunks()
    expected_bytes = b"".join(chunks)

    start = time.perf_counter()
    out = list(decoder._iter_chunks(iter(chunks)))
    elapsed = time.perf_counter() - start

    assert len(out) == 1
    assert type(out[0]) is bytes
    assert out[0] == expected_bytes
    assert elapsed < LINEAR_TIME_BUDGET_SECONDS, (
        f"SSEDecoder._iter_chunks took {elapsed * 1000:.2f} ms for {len(expected_bytes):,} bytes "
        f"({CHUNK_COUNT} x {CHUNK_SIZE} B chunks), exceeding linear-time budget of "
        f"{LINEAR_TIME_BUDGET_SECONDS * 1000:.0f} ms"
    )


@pytest.mark.asyncio
async def test_aiter_chunks_linear_time_large_event() -> None:
    decoder = SSEDecoder()
    chunks = _make_large_sse_chunks()
    expected_bytes = b"".join(chunks)

    start = time.perf_counter()
    out = [chunk async for chunk in decoder._aiter_chunks(_aiter_from_list(chunks))]
    elapsed = time.perf_counter() - start

    assert len(out) == 1
    assert type(out[0]) is bytes
    assert out[0] == expected_bytes
    assert elapsed < LINEAR_TIME_BUDGET_SECONDS, (
        f"SSEDecoder._aiter_chunks took {elapsed * 1000:.2f} ms for {len(expected_bytes):,} bytes "
        f"({CHUNK_COUNT} x {CHUNK_SIZE} B chunks), exceeding linear-time budget of "
        f"{LINEAR_TIME_BUDGET_SECONDS * 1000:.0f} ms"
    )
