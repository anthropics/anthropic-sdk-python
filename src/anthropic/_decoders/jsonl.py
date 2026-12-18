from __future__ import annotations

import json
from copy import copy
from typing_extensions import Generic, TypeVar, Iterator, AsyncIterator

import anyio
import httpx2

from .._compat import cached_property
from .._models import construct_type_unchecked

_T = TypeVar("_T")


class JSONLDecoder(Generic[_T]):
    """A decoder for [JSON Lines](https://jsonlines.org) format.

    This class provides an iterator over a byte-iterator that parses each JSON Line
    into a given type.
    """

    http_response: httpx2.Response
    """The HTTP response this decoder was constructed from"""

    def __init__(
        self,
        *,
        raw_iterator: Iterator[bytes],
        line_type: type[_T],
        http_response: httpx2.Response,
    ) -> None:
        super().__init__()
        self.http_response = http_response
        self._raw_iterator = raw_iterator
        self._line_type = line_type

    @cached_property
    def _iterator(self) -> Iterator[_T]:
        # On a copy, as a generator that referred to this decoder would form a cycle with it, which would leave it to
        # the garbage collector to free a dropped decoder. Made on first use to copy what a subclass sets in `__init__`.
        return copy(self).__decode__()

    def close(self) -> None:
        """Close the response body stream.

        This is called automatically if you consume the entire stream.
        """
        self.http_response.close()

    def __decode__(self) -> Iterator[_T]:
        buf = b""
        try:
            for chunk in self._raw_iterator:
                for line in chunk.splitlines(keepends=True):
                    buf += line
                    if buf.endswith((b"\r", b"\n", b"\r\n")):
                        yield construct_type_unchecked(
                            value=json.loads(buf),
                            type_=self._line_type,
                        )
                        buf = b""

            # flush
            if buf:
                yield construct_type_unchecked(
                    value=json.loads(buf),
                    type_=self._line_type,
                )
        except BaseException:
            # Successful exhaustion closes the response through HTTPX, but a decoding or
            # transport error leaves the connection open unless the consumer also closes it.
            self.close()
            raise

    def __next__(self) -> _T:
        return self._iterator.__next__()

    def __iter__(self) -> Iterator[_T]:
        for item in self._iterator:
            yield item


class AsyncJSONLDecoder(Generic[_T]):
    """A decoder for [JSON Lines](https://jsonlines.org) format.

    This class provides an async iterator over a byte-iterator that parses each JSON Line
    into a given type.
    """

    http_response: httpx2.Response

    def __init__(
        self,
        *,
        raw_iterator: AsyncIterator[bytes],
        line_type: type[_T],
        http_response: httpx2.Response,
    ) -> None:
        super().__init__()
        self.http_response = http_response
        self._raw_iterator = raw_iterator
        self._line_type = line_type

    @cached_property
    def _iterator(self) -> AsyncIterator[_T]:
        # On a copy, as a generator that referred to this decoder would form a cycle with it, which would leave it to
        # the garbage collector to free a dropped decoder. Made on first use to copy what a subclass sets in `__init__`.
        return copy(self).__decode__()

    async def close(self) -> None:
        """Close the response body stream.

        This is called automatically if you consume the entire stream.
        """
        await self.http_response.aclose()

    async def __decode__(self) -> AsyncIterator[_T]:
        buf = b""
        try:
            async for chunk in self._raw_iterator:
                for line in chunk.splitlines(keepends=True):
                    buf += line
                    if buf.endswith((b"\r", b"\n", b"\r\n")):
                        yield construct_type_unchecked(
                            value=json.loads(buf),
                            type_=self._line_type,
                        )
                        buf = b""

            # flush
            if buf:
                yield construct_type_unchecked(
                    value=json.loads(buf),
                    type_=self._line_type,
                )
        except BaseException:
            # Successful exhaustion closes the response through HTTPX, but a decoding or
            # transport error leaves the connection open unless the consumer also closes it.
            # A cancelled read must still let the transport finish asynchronous cleanup.
            with anyio.CancelScope(shield=True):
                await self.close()
            raise

    async def __anext__(self) -> _T:
        return await self._iterator.__anext__()

    async def __aiter__(self) -> AsyncIterator[_T]:
        async for item in self._iterator:
            yield item
