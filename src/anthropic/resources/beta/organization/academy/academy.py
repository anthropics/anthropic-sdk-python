from __future__ import annotations

from ....._compat import cached_property
from .enrollments import (
    Enrollments,
    AsyncEnrollments,
    EnrollmentsWithRawResponse,
    AsyncEnrollmentsWithRawResponse,
    EnrollmentsWithStreamingResponse,
    AsyncEnrollmentsWithStreamingResponse,
)
from ....._resource import SyncAPIResource, AsyncAPIResource

__all__ = ["Academy", "AsyncAcademy"]


class Academy(SyncAPIResource):
    @cached_property
    def enrollments(self) -> Enrollments:
        return Enrollments(self._client)

    @cached_property
    def with_raw_response(self) -> AcademyWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AcademyWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AcademyWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AcademyWithStreamingResponse(self)


class AsyncAcademy(AsyncAPIResource):
    @cached_property
    def enrollments(self) -> AsyncEnrollments:
        return AsyncEnrollments(self._client)

    @cached_property
    def with_raw_response(self) -> AsyncAcademyWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncAcademyWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncAcademyWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncAcademyWithStreamingResponse(self)


class AcademyWithRawResponse:
    def __init__(self, academy: Academy) -> None:
        self._academy = academy

    @cached_property
    def enrollments(self) -> EnrollmentsWithRawResponse:
        return EnrollmentsWithRawResponse(self._academy.enrollments)


class AsyncAcademyWithRawResponse:
    def __init__(self, academy: AsyncAcademy) -> None:
        self._academy = academy

    @cached_property
    def enrollments(self) -> AsyncEnrollmentsWithRawResponse:
        return AsyncEnrollmentsWithRawResponse(self._academy.enrollments)


class AcademyWithStreamingResponse:
    def __init__(self, academy: Academy) -> None:
        self._academy = academy

    @cached_property
    def enrollments(self) -> EnrollmentsWithStreamingResponse:
        return EnrollmentsWithStreamingResponse(self._academy.enrollments)


class AsyncAcademyWithStreamingResponse:
    def __init__(self, academy: AsyncAcademy) -> None:
        self._academy = academy

    @cached_property
    def enrollments(self) -> AsyncEnrollmentsWithStreamingResponse:
        return AsyncEnrollmentsWithStreamingResponse(self._academy.enrollments)
